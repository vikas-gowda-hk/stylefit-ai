"""Catalogue queries."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import ColumnElement, Select, and_, case, exists, func, or_, select, union_all
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, aliased, joinedload, selectinload

from app.core.security import utcnow
from app.models import (
    Brand,
    Category,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    ProductReview,
    ProductSize,
    ProductView,
    WishlistItem,
)

SIZE_ORDER = {s: i for i, s in enumerate(("XXS", "XS", "S", "M", "L", "XL", "XXL", "3XL"))}


@dataclass(slots=True)
class ProductFilters:
    q: str | None = None
    category: str | None = None
    brands: list[str] = field(default_factory=list)
    sizes: list[str] = field(default_factory=list)
    colours: list[str] = field(default_factory=list)
    styles: list[str] = field(default_factory=list)
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    in_stock: bool = False
    include_inactive: bool = False


def with_details(statement: Select) -> Select:
    return statement.options(
        joinedload(Product.brand),
        joinedload(Product.category).joinedload(Category.parent),
        selectinload(Product.images),
        selectinload(Product.sizes),
    )


def _like(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _conditions(filters: ProductFilters) -> list[ColumnElement[bool]]:
    where: list[ColumnElement[bool]] = []
    if not filters.include_inactive:
        where.append(Product.is_active)
    if filters.category:
        parent = aliased(Category)
        where.append(
            Product.category_id.in_(
                select(Category.id)
                .outerjoin(parent, Category.parent_id == parent.id)
                .where(or_(Category.slug == filters.category, parent.slug == filters.category))
            )
        )
    if filters.brands:
        where.append(Product.brand_id.in_(select(Brand.id).where(Brand.slug.in_(filters.brands))))
    if filters.colours:
        where.append(Product.colour_name.in_(filters.colours))
    if filters.styles:
        where.append(Product.styles.overlap(filters.styles))
    if filters.sizes:
        where.append(
            exists().where(
                ProductSize.product_id == Product.id, ProductSize.size.in_(filters.sizes), ProductSize.stock > 0
            )
        )
    if filters.in_stock:
        where.append(exists().where(ProductSize.product_id == Product.id, ProductSize.stock > 0))
    if filters.min_price is not None:
        where.append(Product.price >= filters.min_price)
    if filters.max_price is not None:
        where.append(Product.price <= filters.max_price)
    # Every word must match somewhere, so "navy tee" finds navy tees rather than anything navy.
    for word in (filters.q or "").lower().split()[:8]:
        stem = word[:-1] if len(word) > 3 and word.endswith("s") else word
        pattern = _like(stem)
        where.append(
            or_(
                Product.name.ilike(pattern),
                Product.colour_name.ilike(pattern),
                Product.material.ilike(pattern),
                func.array_to_string(Product.styles, " ").ilike(pattern),
                Product.brand_id.in_(select(Brand.id).where(Brand.name.ilike(pattern))),
                Product.category_id.in_(
                    select(Category.id).where(or_(Category.name.ilike(pattern), Category.slug.ilike(_like(word))))
                ),
            )
        )
    return where


def list_products(
    db: Session, filters: ProductFilters, sort: str, page: int, page_size: int
) -> tuple[list[Product], int]:
    where = _conditions(filters)
    order = {
        "featured": [Product.is_featured.desc(), Product.created_at.desc()],
        "newest": [Product.created_at.desc()],
        "price_asc": [Product.price.asc()],
        "price_desc": [Product.price.desc()],
        "name": [Product.name.asc()],
    }[sort]
    total = db.scalar(select(func.count()).select_from(Product).where(*where)) or 0
    statement = (
        with_details(select(Product))
        .where(*where)
        .order_by(*order, Product.id)
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return list(db.scalars(statement)), total


def facets(db: Session, filters: ProductFilters) -> dict:
    """Filter options available for a category or search, ignoring the other active filters."""
    matching = select(Product.id).where(*_conditions(ProductFilters(q=filters.q, category=filters.category))).subquery()
    ids = select(matching.c.id)
    brands = db.execute(
        select(Brand.slug, Brand.name, func.count())
        .join(Product)
        .where(Product.id.in_(ids))
        .group_by(Brand.id)
        .order_by(Brand.name)
    ).all()
    colours = db.execute(
        select(Product.colour_name, func.min(Product.colour_hex), func.count())
        .where(Product.id.in_(ids))
        .group_by(Product.colour_name)
        .order_by(Product.colour_name)
    ).all()
    sizes = db.execute(
        select(ProductSize.size, func.count())
        .where(ProductSize.product_id.in_(ids), ProductSize.stock > 0)
        .group_by(ProductSize.size)
    ).all()
    low, high = db.execute(select(func.min(Product.price), func.max(Product.price)).where(Product.id.in_(ids))).one()
    ordered = sorted(
        sizes,
        key=lambda r: (0, SIZE_ORDER[r[0]]) if r[0] in SIZE_ORDER else (1, int(r[0])) if r[0].isdigit() else (2, 0),
    )
    return {
        "brands": [{"value": slug, "label": name, "count": n} for slug, name, n in brands],
        "colours": [{"value": name, "label": name, "count": n, "hex": hex_} for name, hex_, n in colours],
        "sizes": [{"value": size, "label": size, "count": n} for size, n in ordered],
        "min_price": low or Decimal(0),
        "max_price": high or Decimal(0),
    }


def get_by_ref(db: Session, ref: str, include_inactive: bool = False) -> Product | None:
    """Find a product by UUID or slug."""
    try:
        condition = Product.id == uuid.UUID(ref)
    except ValueError:
        condition = Product.slug == ref
    statement = with_details(select(Product)).where(condition)
    if not include_inactive:
        statement = statement.where(Product.is_active)
    return db.scalar(statement)


def get_many(db: Session, ids: list[uuid.UUID]) -> list[Product]:
    """Load products, keeping the order of `ids`."""
    found = {p.id: p for p in db.scalars(with_details(select(Product)).where(Product.id.in_(ids), Product.is_active))}
    return [found[i] for i in ids if i in found]


def variants(db: Session, product: Product) -> list[Product]:
    if not product.style_code:
        return [product]
    return list(
        db.scalars(
            with_details(select(Product))
            .where(Product.style_code == product.style_code, Product.is_active)
            .order_by(Product.created_at, Product.id)
        )
    )


def ratings(db: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[float, int]]:
    if not ids:
        return {}
    rows = db.execute(
        select(ProductReview.product_id, func.avg(ProductReview.rating), func.count())
        .where(ProductReview.product_id.in_(ids))
        .group_by(ProductReview.product_id)
    )
    return {pid: (round(float(average), 1), count) for pid, average, count in rows}


def record_view(db: Session, user_id: uuid.UUID, product_id: uuid.UUID) -> None:
    now = utcnow()
    db.execute(
        insert(ProductView)
        .values(user_id=user_id, product_id=product_id, view_count=1, last_viewed_at=now)
        .on_conflict_do_update(
            index_elements=["user_id", "product_id"],
            set_={"view_count": ProductView.view_count + 1, "last_viewed_at": now},
        )
    )


def has_purchased(db: Session, user_id: uuid.UUID, product_id: uuid.UUID) -> bool:
    return bool(
        db.scalar(
            select(
                exists().where(
                    OrderItem.order_id == Order.id,
                    Order.user_id == user_id,
                    OrderItem.product_id == product_id,
                    Order.status == OrderStatus.DELIVERED,
                )
            )
        )
    )


def activity_scores(db: Session, days: int = 30) -> dict[uuid.UUID, float]:
    """Recent interest per product: an order line counts 4, a wishlist save 2 and a viewer 1."""
    since: datetime = utcnow() - timedelta(days=days)
    events = union_all(
        select(OrderItem.product_id.label("pid"), (4 * func.count()).label("score"))
        .join(Order)
        .where(Order.created_at >= since, Order.status != OrderStatus.CANCELLED, OrderItem.product_id.is_not(None))
        .group_by(OrderItem.product_id),
        select(WishlistItem.product_id, 2 * func.count())
        .where(WishlistItem.created_at >= since)
        .group_by(WishlistItem.product_id),
        select(ProductView.product_id, func.count())
        .where(ProductView.last_viewed_at >= since)
        .group_by(ProductView.product_id),
    ).subquery()
    rows = db.execute(
        select(events.c.pid, func.sum(events.c.score))
        .join(Product, and_(Product.id == events.c.pid, Product.is_active))
        .group_by(events.c.pid)
    )
    return {pid: float(score) for pid, score in rows}


def counts_by_category(db: Session) -> dict[uuid.UUID, int]:
    return dict(
        db.execute(
            select(Product.category_id, func.count()).where(Product.is_active).group_by(Product.category_id)
        ).all()
    )


def counts_by_brand(db: Session) -> dict[uuid.UUID, int]:
    active = func.sum(case((Product.is_active, 1), else_=0))
    return {k: int(v) for k, v in db.execute(select(Product.brand_id, active).group_by(Product.brand_id)).all()}
