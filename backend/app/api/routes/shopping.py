from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUser, Db, PageNumber, PageSize
from app.core.rate_limit import rate_limit
from app.models import OrderStatus
from app.schemas.catalogue import ProductCard
from app.schemas.commerce import CartAddIn, CartOut, CartUpdateIn, OrderCreateIn, OrderOut, WishlistAddIn
from app.schemas.common import Page
from app.services import cart, orders
from app.services.payment import PaymentGateway, get_payment_gateway

router = APIRouter(prefix="/api")
Gateway = Annotated[PaymentGateway, Depends(get_payment_gateway)]


@router.get("/cart", tags=["Cart"])
def read_cart(user: CurrentUser, db: Db) -> CartOut:
    """The cart with totals and any stock problems."""
    return cart.get_cart(db, user.id)


@router.post("/cart", status_code=status.HTTP_201_CREATED, tags=["Cart"])
def add_to_cart(data: CartAddIn, user: CurrentUser, db: Db) -> CartOut:
    """Add a size. Adding it again raises the quantity."""
    cart.add_item(db, user.id, data.product_size_id, data.quantity)
    return cart.get_cart(db, user.id)


@router.put("/cart/{item_id}", tags=["Cart"])
def update_cart_item(item_id: uuid.UUID, data: CartUpdateIn, user: CurrentUser, db: Db) -> CartOut:
    """Change the quantity or size."""
    cart.update_item(db, user.id, item_id, data.quantity, data.product_size_id)
    return cart.get_cart(db, user.id)


@router.delete("/cart/{item_id}", tags=["Cart"])
def remove_cart_item(item_id: uuid.UUID, user: CurrentUser, db: Db) -> CartOut:
    """Remove a line."""
    cart.remove_item(db, user.id, item_id)
    return cart.get_cart(db, user.id)


@router.get("/wishlist", tags=["Wishlist"])
def read_wishlist(user: CurrentUser, db: Db) -> list[ProductCard]:
    """Saved products, newest first."""
    return cart.get_wishlist(db, user.id)


@router.post("/wishlist", status_code=status.HTTP_201_CREATED, tags=["Wishlist"])
def add_to_wishlist(data: WishlistAddIn, user: CurrentUser, db: Db) -> list[ProductCard]:
    """Save a product. Safe to repeat."""
    cart.add_to_wishlist(db, user.id, data.product_id)
    return cart.get_wishlist(db, user.id)


@router.delete("/wishlist/{product_id}", tags=["Wishlist"])
def remove_from_wishlist(product_id: uuid.UUID, user: CurrentUser, db: Db) -> list[ProductCard]:
    """Remove a saved product. Safe to repeat."""
    cart.remove_from_wishlist(db, user.id, product_id)
    return cart.get_wishlist(db, user.id)


@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    tags=["Orders"],
    dependencies=[Depends(rate_limit("orders", "20/minute"))],
)
def create_order(data: OrderCreateIn, user: CurrentUser, db: Db, gateway: Gateway) -> OrderOut:
    """Buy everything in the cart. Card payments are simulated: no money moves."""
    return orders.to_order_out(orders.place_order(db, user, data, gateway))


@router.get("/orders", tags=["Orders"])
def list_orders(user: CurrentUser, db: Db, page: PageNumber = 1, page_size: PageSize = 10) -> Page[OrderOut]:
    """Your orders, newest first."""
    rows, total = orders.list_orders(db, user_id=user.id, page=page, page_size=page_size)
    return Page.build([orders.to_order_out(o) for o, _ in rows], total, page, page_size)


@router.get("/orders/{order_id}", tags=["Orders"])
def read_order(order_id: uuid.UUID, user: CurrentUser, db: Db) -> OrderOut:
    """One of your orders."""
    return orders.to_order_out(orders.require_order(db, order_id, user.id))


@router.post("/orders/{order_id}/cancel", tags=["Orders"])
def cancel_order(order_id: uuid.UUID, user: CurrentUser, db: Db, gateway: Gateway) -> OrderOut:
    """Cancel before shipping. Restores stock and refunds the mock payment."""
    order = orders.require_order(db, order_id, user.id, lock=True)
    return orders.to_order_out(orders.change_status(db, order, OrderStatus.CANCELLED, gateway))
