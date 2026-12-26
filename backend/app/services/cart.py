"""Shopping cart and wishlist."""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.exceptions import InvalidInputError, NotFoundError
from app.models import CartItem, Category, Product, ProductSize, WishlistItem
from app.repositories import products as product_repo
from app.schemas.catalogue import ProductCard
from app.schemas.commerce import CartItemOut, CartOut
from app.services import catalogue

MAX_QUANTITY = 10


def shipping_for(subtotal: Decimal) -> Decimal:
    settings = get_settings()
    return (
        Decimal(0) if subtotal == 0 or subtotal >= settings.free_shipping_threshold else Decimal(settings.shipping_fee)
    )


def load_items(db: Session, user_id: uuid.UUID) -> list[CartItem]:
    product = joinedload(CartItem.product_size).joinedload(ProductSize.product)
    return list(
        db.scalars(
            select(CartItem)
            .where(CartItem.user_id == user_id)
            .order_by(CartItem.created_at, CartItem.id)
            .options(
                product.joinedload(Product.brand),
                product.joinedload(Product.category).joinedload(Category.parent),
                product.selectinload(Product.images),
                product.selectinload(Product.sizes),
            )
        )
    )


def problem_with(item: CartItem) -> str | None:
    size = item.product_size
    if not size.product.is_active:
        return "This product is no longer sold. Remove it to continue."
    if size.stock == 0:
        return f"Size {size.size} is sold out. Choose another size or remove it."
    if size.stock < item.quantity:
        return f"Only {size.stock} left in size {size.size}. Lower the quantity."
    return None


def get_cart(db: Session, user_id: uuid.UUID) -> CartOut:
    items = load_items(db, user_id)
    ratings = product_repo.ratings(db, [i.product_size.product_id for i in items])
    lines = [
        CartItemOut(
            id=i.id,
            product=catalogue.to_card(i.product_size.product, ratings),
            product_size_id=i.product_size_id,
            size=i.product_size.size,
            quantity=i.quantity,
            available=i.product_size.stock,
            line_total=i.product_size.product.price * i.quantity,
            problem=problem_with(i),
        )
        for i in items
    ]
    subtotal = sum((line.line_total for line in lines), Decimal(0))
    shipping = shipping_for(subtotal)
    return CartOut(
        items=lines,
        item_count=sum(i.quantity for i in items),
        subtotal=subtotal,
        shipping_fee=shipping,
        total=subtotal + shipping,
        free_shipping_threshold=Decimal(get_settings().free_shipping_threshold),
        can_checkout=bool(lines) and all(line.problem is None for line in lines),
    )


def _require_size(db: Session, size_id: uuid.UUID) -> ProductSize:
    size = db.scalar(select(ProductSize).join(Product).where(ProductSize.id == size_id, Product.is_active))
    if size is None:
        raise NotFoundError("This size is no longer available.")
    return size


def _check_quantity(size: ProductSize, quantity: int) -> None:
    if size.stock == 0:
        raise InvalidInputError(f"Size {size.size} is sold out.", code="out_of_stock")
    if quantity > size.stock:
        raise InvalidInputError(f"Only {size.stock} left in size {size.size}.", code="out_of_stock")
    if quantity > MAX_QUANTITY:
        raise InvalidInputError(f"You can buy up to {MAX_QUANTITY} of one item.", code="quantity_limit")


def add_item(db: Session, user_id: uuid.UUID, size_id: uuid.UUID, quantity: int) -> None:
    size = _require_size(db, size_id)
    existing = db.scalar(select(CartItem).where(CartItem.user_id == user_id, CartItem.product_size_id == size_id))
    total = quantity + (existing.quantity if existing else 0)
    _check_quantity(size, total)
    db.execute(
        insert(CartItem)
        .values(id=uuid.uuid4(), user_id=user_id, product_size_id=size_id, quantity=total)
        .on_conflict_do_update(constraint="uq_cart_items_user_size", set_={"quantity": total, "updated_at": func.now()})
    )
    db.commit()


def _require_item(db: Session, user_id: uuid.UUID, item_id: uuid.UUID) -> CartItem:
    item = db.scalar(select(CartItem).where(CartItem.id == item_id, CartItem.user_id == user_id))
    if item is None:
        raise NotFoundError("This item is not in your cart.")
    return item


def update_item(
    db: Session, user_id: uuid.UUID, item_id: uuid.UUID, quantity: int | None, size_id: uuid.UUID | None
) -> None:
    item = _require_item(db, user_id, item_id)
    size = _require_size(db, size_id or item.product_size_id)
    wanted = quantity or item.quantity
    if size_id and size_id != item.product_size_id:
        if size.product_id != db.scalar(select(ProductSize.product_id).where(ProductSize.id == item.product_size_id)):
            raise InvalidInputError("Choose a size of the same product.")
        duplicate = db.scalar(select(CartItem).where(CartItem.user_id == user_id, CartItem.product_size_id == size_id))
        if duplicate:  # merge with the line that already has this size
            wanted = min(wanted + duplicate.quantity, MAX_QUANTITY)
            _check_quantity(size, wanted)
            db.delete(duplicate)
            db.flush()
    _check_quantity(size, wanted)
    item.product_size_id, item.quantity = size.id, wanted
    db.commit()


def remove_item(db: Session, user_id: uuid.UUID, item_id: uuid.UUID) -> None:
    db.delete(_require_item(db, user_id, item_id))
    db.commit()


# ---------------------------------------------------------------- wishlist


def get_wishlist(db: Session, user_id: uuid.UUID) -> list[ProductCard]:
    ids = list(
        db.scalars(
            select(WishlistItem.product_id)
            .where(WishlistItem.user_id == user_id)
            .order_by(WishlistItem.created_at.desc())
        )
    )
    return catalogue.to_cards(db, product_repo.get_many(db, ids))


def add_to_wishlist(db: Session, user_id: uuid.UUID, product_id: uuid.UUID) -> None:
    catalogue.require_product(db, product_id)
    db.execute(
        insert(WishlistItem)
        .values(id=uuid.uuid4(), user_id=user_id, product_id=product_id)
        .on_conflict_do_nothing(constraint="uq_wishlists_user_product")
    )
    db.commit()


def remove_from_wishlist(db: Session, user_id: uuid.UUID, product_id: uuid.UUID) -> None:
    db.execute(delete(WishlistItem).where(WishlistItem.user_id == user_id, WishlistItem.product_id == product_id))
    db.commit()
