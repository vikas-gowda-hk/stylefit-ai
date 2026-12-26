"""Checkout and the order life cycle."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, InvalidInputError, NotFoundError
from app.models import Order, OrderItem, OrderStatus, PaymentMethod, PaymentStatus, ProductSize, User
from app.schemas.commerce import OrderCreateIn, OrderItemOut, OrderOut, ShippingAddress
from app.services import cart, users
from app.services.payment import PaymentGateway
from app.services.storage import media_url

TRANSITIONS: dict[OrderStatus, tuple[OrderStatus, ...]] = {
    OrderStatus.PLACED: (OrderStatus.PACKED, OrderStatus.CANCELLED),
    OrderStatus.PACKED: (OrderStatus.SHIPPED, OrderStatus.CANCELLED),
    OrderStatus.SHIPPED: (OrderStatus.DELIVERED,),
    OrderStatus.DELIVERED: (),
    OrderStatus.CANCELLED: (),
}
CUSTOMER_CAN_CANCEL = {OrderStatus.PLACED, OrderStatus.PACKED}


def to_order_out(order: Order, customer_email: str | None = None) -> OrderOut:
    return OrderOut(
        id=order.id,
        number=f"SF{order.number}",
        status=order.status,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        payment_reference=order.payment_reference,
        is_mock_payment=order.payment_method is PaymentMethod.MOCK_CARD,
        subtotal=order.subtotal,
        shipping_fee=order.shipping_fee,
        total=order.total,
        item_count=sum(i.quantity for i in order.items),
        address=ShippingAddress(
            full_name=order.ship_name,
            phone=order.ship_phone,
            line1=order.ship_line1,
            line2=order.ship_line2,
            city=order.ship_city,
            state=order.ship_state,
            pincode=order.ship_pincode,
        ),
        items=[
            OrderItemOut(
                id=i.id,
                product_id=i.product_id,
                product_name=i.product_name,
                brand_name=i.brand_name,
                colour_name=i.colour_name,
                size=i.size,
                image=media_url(i.image_key),
                unit_price=i.unit_price,
                quantity=i.quantity,
                line_total=i.unit_price * i.quantity,
            )
            for i in order.items
        ],
        can_cancel=order.status in CUSTOMER_CAN_CANCEL,
        next_statuses=list(TRANSITIONS[order.status]),
        created_at=order.created_at,
        updated_at=order.updated_at,
        customer_email=customer_email,
    )


def place_order(db: Session, user: User, data: OrderCreateIn, gateway: PaymentGateway) -> Order:
    """Turn the cart into an order in one transaction.

    The user row is locked first, so a double click cannot place two orders. Stock rows are then
    locked in a fixed order, so two shoppers can neither oversell an item nor deadlock.
    """
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    items = cart.load_items(db, user.id)
    if not items:
        raise InvalidInputError("Your cart is empty.", code="cart_empty")
    size_ids = sorted(i.product_size_id for i in items)
    db.scalars(
        select(ProductSize)
        .where(ProductSize.id.in_(size_ids))
        .order_by(ProductSize.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()
    problems = [f"{i.product_size.product.name}: {p}" for i in items if (p := cart.problem_with(i))]
    if problems:
        raise ConflictError(problems[0], code="stock_changed")

    if data.address_id:
        address = users.require_address(db, user.id, data.address_id)
    elif data.save_address:
        address = users.save_address(db, user.id, data.address, commit=False)
    else:
        address = data.address

    subtotal = sum((i.product_size.product.price * i.quantity for i in items), Decimal(0))
    shipping = cart.shipping_for(subtotal)
    # The mock gateway answers instantly. A real one should reserve stock first and confirm by webhook.
    payment = gateway.charge(subtotal + shipping, data.payment_method, data.mock_payment_token)

    order = Order(
        user_id=user.id,
        status=OrderStatus.PLACED,
        payment_method=data.payment_method,
        payment_status=payment.status,
        payment_reference=payment.reference,
        subtotal=subtotal,
        shipping_fee=shipping,
        total=subtotal + shipping,
        ship_name=address.full_name,
        ship_phone=address.phone,
        ship_line1=address.line1,
        ship_line2=address.line2,
        ship_city=address.city,
        ship_state=address.state,
        ship_pincode=address.pincode,
    )
    for item in items:
        size, product = item.product_size, item.product_size.product
        size.stock -= item.quantity
        order.items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                brand_name=product.brand.name,
                colour_name=product.colour_name,
                size=size.size,
                image_key=product.images[0].storage_key if product.images else None,
                unit_price=product.price,
                quantity=item.quantity,
            )
        )
        db.delete(item)
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def list_orders(
    db: Session,
    *,
    user_id: uuid.UUID | None = None,
    status: OrderStatus | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[tuple[Order, str | None]], int]:
    """Orders with the customer's email, newest first."""
    where = []
    if user_id:
        where.append(Order.user_id == user_id)
    if status:
        where.append(Order.status == status)
    if q:
        digits = q.upper().removeprefix("SF")
        where.append(
            Order.number == int(digits)
            if digits.isdigit() and len(digits) < 10
            else User.email.ilike(f"%{q.replace('%', '')}%")
        )
    base = select(Order, User.email).outerjoin(User, User.id == Order.user_id).where(*where)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        base.options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return [(order, email) for order, email in rows], total


def require_order(db: Session, order_id: uuid.UUID, user_id: uuid.UUID | None = None, lock: bool = False) -> Order:
    statement = select(Order).where(Order.id == order_id).options(selectinload(Order.items))
    if user_id:
        statement = statement.where(Order.user_id == user_id)
    if lock:
        statement = statement.with_for_update(of=Order)
    order = db.scalar(statement)
    if order is None:
        raise NotFoundError("Order not found.")
    return order


def change_status(db: Session, order: Order, status: OrderStatus, gateway: PaymentGateway) -> Order:
    if status not in TRANSITIONS[order.status]:
        raise ConflictError(
            f"An order that is {order.status.value} cannot be changed to {status.value}.", code="invalid_transition"
        )
    if status is OrderStatus.CANCELLED:
        _restore_stock(db, order)
        if order.payment_status is PaymentStatus.PAID:
            gateway.refund(order.payment_reference)
            order.payment_status = PaymentStatus.REFUNDED
        else:
            order.payment_status = PaymentStatus.VOID
    elif status is OrderStatus.DELIVERED and order.payment_method is PaymentMethod.CASH_ON_DELIVERY:
        order.payment_status = PaymentStatus.PAID
    order.status = status
    db.commit()
    db.refresh(order)
    return order


def _restore_stock(db: Session, order: Order) -> None:
    wanted = {(i.product_id, i.size): i.quantity for i in order.items if i.product_id}
    sizes = db.scalars(
        select(ProductSize)
        .where(ProductSize.product_id.in_({pid for pid, _ in wanted}))
        .order_by(ProductSize.id)
        .with_for_update()
    )
    for size in sizes:
        size.stock += wanted.get((size.product_id, size.size), 0)
