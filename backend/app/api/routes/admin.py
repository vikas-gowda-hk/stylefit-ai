from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import AdminUser, Db, PageNumber, PageSize, get_admin
from app.models import OrderStatus
from app.repositories import products as repo
from app.schemas.admin import AdminDashboardOut, AdminUserOut, AdminUserUpdateIn, TryOnStats
from app.schemas.catalogue import ProductDetail
from app.schemas.commerce import OrderOut, OrderStatusIn
from app.schemas.common import Page
from app.services import catalogue, dashboard, orders
from app.services.payment import PaymentGateway, get_payment_gateway

router = APIRouter(prefix="/api/admin", tags=["Admin"], dependencies=[Depends(get_admin)])
Search = Annotated[str | None, Query(max_length=100)]


@router.get("/dashboard")
def read_dashboard(db: Db) -> AdminDashboardOut:
    """Sales, stock, customers and try-on figures."""
    return dashboard.for_admin(db)


@router.get("/tryon-stats")
def read_tryon_stats(db: Db) -> TryOnStats:
    """Try-on usage, success and speed."""
    return dashboard.tryon_stats(db)


@router.get("/users")
def list_users(db: Db, q: Search = None, page: PageNumber = 1, page_size: PageSize = 20) -> Page[AdminUserOut]:
    """Search users by name or email."""
    items, total = dashboard.list_users(db, q, page, page_size)
    return Page.build(items, total, page, page_size)


@router.patch("/users/{user_id}")
def update_user(user_id: uuid.UUID, data: AdminUserUpdateIn, admin: AdminUser, db: Db) -> AdminUserOut:
    """Change a user's role or access. Not possible on yourself."""
    return dashboard.update_user(db, admin, user_id, data)


@router.get("/products")
def list_products(db: Db, q: Search = None, page: PageNumber = 1, page_size: PageSize = 20) -> Page[ProductDetail]:
    """Includes hidden products."""
    products, total = repo.list_products(db, repo.ProductFilters(q=q, include_inactive=True), "newest", page, page_size)
    return Page.build([catalogue.to_detail(db, p) for p in products], total, page, page_size)


@router.get("/products/{product_id}")
def read_product(product_id: uuid.UUID, db: Db) -> ProductDetail:
    """One product, hidden or not."""
    return catalogue.to_detail(db, catalogue.require_product(db, product_id, include_inactive=True))


@router.get("/orders")
def list_orders(
    db: Db, q: Search = None, status: OrderStatus | None = None, page: PageNumber = 1, page_size: PageSize = 20
) -> Page[OrderOut]:
    """Search orders by number or email, or filter by status."""
    rows, total = orders.list_orders(db, status=status, q=q, page=page, page_size=page_size)
    return Page.build([orders.to_order_out(o, email) for o, email in rows], total, page, page_size)


@router.patch("/orders/{order_id}")
def update_order(
    order_id: uuid.UUID, data: OrderStatusIn, db: Db, gateway: Annotated[PaymentGateway, Depends(get_payment_gateway)]
) -> OrderOut:
    """Move an order to its next status."""
    order = orders.require_order(db, order_id, lock=True)
    return orders.to_order_out(orders.change_status(db, order, data.status, gateway))
