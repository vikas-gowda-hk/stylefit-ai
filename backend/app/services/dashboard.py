"""Aggregates for the shopper dashboard and the admin panel."""

from __future__ import annotations

import uuid
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import utcnow
from app.models import (
    CartItem,
    Order,
    OrderStatus,
    PaymentStatus,
    Product,
    ProductSize,
    ProductView,
    TryOnStatus,
    TryOnUsage,
    User,
    UserRole,
    WishlistItem,
)
from app.schemas.admin import (
    ActivityItem,
    AdminDashboardOut,
    AdminUserOut,
    AdminUserUpdateIn,
    DayPoint,
    LowStock,
    TryOnStats,
    UserDashboardOut,
)
from app.services import auth, orders, tryon

LOW_STOCK = 5
INDIA_DAY = "Asia/Kolkata"


def for_shopper(db: Session, user: User) -> UserDashboardOut:
    def count(model, *where) -> int:
        return db.scalar(select(func.count()).select_from(model).where(model.user_id == user.id, *where)) or 0

    recent, order_count = orders.list_orders(db, user_id=user.id, page_size=3)
    saved, saved_count = tryon.history(db, user.id, True, 1, 4)
    activity = [
        ActivityItem(
            kind="order", text=f"Order SF{o.number} is {o.status.value}", link=f"/orders/{o.id}", at=o.updated_at
        )
        for o, _ in recent
    ]
    for name, slug, at in db.execute(
        select(Product.name, Product.slug, WishlistItem.created_at)
        .join(WishlistItem)
        .where(WishlistItem.user_id == user.id)
        .order_by(WishlistItem.created_at.desc())
        .limit(5)
    ):
        activity.append(ActivityItem(kind="wishlist", text=f"Saved {name}", link=f"/products/{slug}", at=at))
    for name, slug, at in db.execute(
        select(Product.name, Product.slug, ProductView.last_viewed_at)
        .join(ProductView)
        .where(ProductView.user_id == user.id)
        .order_by(ProductView.last_viewed_at.desc())
        .limit(5)
    ):
        activity.append(ActivityItem(kind="view", text=f"Viewed {name}", link=f"/products/{slug}", at=at))
    for session in tryon.history(db, user.id, False, 1, 5)[0]:
        name = session.product.name if session.product else "a removed product"
        activity.append(
            ActivityItem(kind="tryon", text=f"Tried on {name}", link="/account/try-ons", at=session.created_at)
        )
    activity.sort(key=lambda a: a.at, reverse=True)
    return UserDashboardOut(
        order_count=order_count,
        wishlist_count=count(WishlistItem),
        saved_tryon_count=saved_count,
        cart_count=count(CartItem),
        recent_orders=[orders.to_order_out(o) for o, _ in recent],
        recent_tryons=[tryon.to_out(s) for s in saved],
        activity=activity[:8],
    )


def tryon_stats(db: Session) -> TryOnStats:
    """Read from the anonymous usage table, so deleting photos does not change the figures."""
    info = tryon.service_info()
    done = TryOnUsage.status == TryOnStatus.COMPLETED
    total, completed, failed, average = db.execute(
        select(
            func.count(),
            func.count(case((done, 1))),
            func.count(case((TryOnUsage.status == TryOnStatus.FAILED, 1))),
            func.avg(case((done, TryOnUsage.duration_ms))),
        ).select_from(TryOnUsage)
    ).one()
    top = db.execute(
        select(Product.name, func.count().label("n"))
        .join(TryOnUsage, TryOnUsage.product_id == Product.id)
        .group_by(Product.id)
        .order_by(func.count().desc(), Product.name)
        .limit(5)
    )
    return TryOnStats(
        configured=info.configured,
        message=info.message,
        total=total,
        completed=completed,
        failed=failed,
        average_seconds=round(float(average) / 1000, 1) if average is not None else None,
        top_products=[{"name": name, "count": n} for name, n in top],
    )


def for_admin(db: Session, days: int = 14) -> AdminDashboardOut:
    today = db.scalar(select(func.date(func.timezone(INDIA_DAY, func.now()))))
    since = utcnow() - timedelta(days=days + 1)
    order_day = func.date(func.timezone(INDIA_DAY, Order.created_at))
    tryon_day = func.date(func.timezone(INDIA_DAY, TryOnUsage.created_at))
    earned = func.coalesce(func.sum(case((Order.payment_status == PaymentStatus.PAID, Order.total))), 0)
    order_rows = {
        day: (n, revenue)
        for day, n, revenue in db.execute(
            select(order_day, func.count(), earned).where(Order.created_at >= since).group_by(order_day)
        )
    }
    tryon_rows = dict(
        db.execute(select(tryon_day, func.count()).where(TryOnUsage.created_at >= since).group_by(tryon_day)).all()
    )
    daily = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        n, revenue = order_rows.get(day, (0, Decimal(0)))
        daily.append(DayPoint(day=day, orders=n, revenue=revenue, tryons=tryon_rows.get(day, 0)))
    low = db.execute(
        select(Product.id, Product.name, Product.colour_name, ProductSize.size, ProductSize.stock)
        .join(ProductSize)
        .where(Product.is_active, ProductSize.stock <= LOW_STOCK)
        .order_by(ProductSize.stock, Product.name)
        .limit(8)
    )
    recent, total = orders.list_orders(db, page_size=6)
    return AdminDashboardOut(
        revenue=db.scalar(
            select(func.coalesce(func.sum(Order.total), 0)).where(Order.payment_status == PaymentStatus.PAID)
        ),
        orders_total=total,
        orders_open=db.scalar(
            select(func.count())
            .select_from(Order)
            .where(Order.status.in_((OrderStatus.PLACED, OrderStatus.PACKED, OrderStatus.SHIPPED)))
        ),
        customers=db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.CUSTOMER)),
        active_products=db.scalar(select(func.count()).select_from(Product).where(Product.is_active)),
        daily=daily,
        low_stock=[LowStock(product_id=i, name=n, colour=c, size=s, stock=k) for i, n, c, s, k in low],
        recent_orders=[orders.to_order_out(o, email) for o, email in recent],
        tryon=tryon_stats(db),
    )


def list_users(db: Session, q: str | None, page: int, page_size: int) -> tuple[list[AdminUserOut], int]:
    where = []
    if q:
        pattern = f"%{q.replace('%', '').strip()}%"
        where.append(or_(User.email.ilike(pattern), User.full_name.ilike(pattern)))
    total = db.scalar(select(func.count()).select_from(User).where(*where)) or 0
    count = select(func.count()).select_from(Order).where(Order.user_id == User.id).scalar_subquery()
    rows = db.execute(
        select(User, count)
        .where(*where)
        .order_by(User.created_at.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return [_admin_user(user, n) for user, n in rows], total


def _admin_user(user: User, order_count: int) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
        is_active=user.is_active,
        email_verified=user.email_verified_at is not None,
        order_count=order_count,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


def update_user(db: Session, admin: User, user_id: uuid.UUID, data: AdminUserUpdateIn) -> AdminUserOut:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    if user.id == admin.id:
        raise ConflictError("You cannot change your own role or access. Ask another admin.")
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
        if not data.is_active:
            auth.revoke_all(db, user.id)
    db.commit()
    count = db.scalar(select(func.count()).select_from(Order).where(Order.user_id == user.id)) or 0
    return _admin_user(user, count)
