from __future__ import annotations

import uuid
from datetime import date, datetime

from app.models.user import UserRole
from app.schemas.commerce import OrderOut
from app.schemas.common import ApiModel, InputModel, Money
from app.schemas.tryon import TryOnOut


class DayPoint(ApiModel):
    day: date
    orders: int
    revenue: Money
    tryons: int


class LowStock(ApiModel):
    product_id: uuid.UUID
    name: str
    colour: str
    size: str
    stock: int


class TryOnStats(ApiModel):
    configured: bool
    message: str
    total: int
    completed: int
    failed: int
    average_seconds: float | None
    top_products: list[dict[str, str | int]]


class AdminDashboardOut(ApiModel):
    revenue: Money
    orders_total: int
    orders_open: int
    customers: int
    active_products: int
    daily: list[DayPoint]
    low_stock: list[LowStock]
    recent_orders: list[OrderOut]
    tryon: TryOnStats


class AdminUserOut(ApiModel):
    id: uuid.UUID
    email: str
    full_name: str
    phone: str | None
    role: UserRole
    is_active: bool
    email_verified: bool
    order_count: int
    created_at: datetime
    last_login_at: datetime | None


class AdminUserUpdateIn(InputModel):
    is_active: bool | None = None
    role: UserRole | None = None


class ActivityItem(ApiModel):
    kind: str
    text: str
    link: str | None
    at: datetime


class UserDashboardOut(ApiModel):
    order_count: int
    wishlist_count: int
    saved_tryon_count: int
    cart_count: int
    recent_orders: list[OrderOut]
    recent_tryons: list[TryOnOut]
    activity: list[ActivityItem]
