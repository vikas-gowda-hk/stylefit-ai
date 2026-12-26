"""Categories, brands, products and reviews."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UuidPk, enum_column


class GarmentArea(enum.StrEnum):
    UPPER_BODY = "upper_body"
    LOWER_BODY = "lower_body"
    FULL_BODY = "full_body"


class Category(TimestampMixin, Base):
    """Two levels: an audience (Men) and its garment types (Men > Shirts)."""

    __tablename__ = "categories"

    id: Mapped[UuidPk]
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    garment_area: Mapped[GarmentArea | None] = mapped_column(enum_column(GarmentArea, "garment_area"))
    sort_order: Mapped[int] = mapped_column(SmallInteger, default=0)

    parent: Mapped[Category | None] = relationship(remote_side="Category.id", back_populates="children")
    children: Mapped[list[Category]] = relationship(back_populates="parent", order_by="Category.sort_order")


class Brand(TimestampMixin, Base):
    __tablename__ = "brands"

    id: Mapped[UuidPk]
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str] = mapped_column(String(300), default="")


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    id: Mapped[UuidPk]
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    name: Mapped[str] = mapped_column(String(140))
    style_code: Mapped[str | None] = mapped_column(String(40), index=True)
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"), index=True)
    brand_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("brands.id", ondelete="RESTRICT"), index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), index=True)
    colour_name: Mapped[str] = mapped_column(String(40))
    colour_hex: Mapped[str] = mapped_column(String(7))
    material: Mapped[str] = mapped_column(String(160))
    fit: Mapped[str] = mapped_column(String(40))
    care: Mapped[str] = mapped_column(String(300))
    description: Mapped[str] = mapped_column(Text)
    styles: Mapped[list[str]] = mapped_column(ARRAY(String(32)), default=list, server_default=text("'{}'"))
    garment_area: Mapped[GarmentArea] = mapped_column(enum_column(GarmentArea, "garment_area"))
    is_featured: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))

    category: Mapped[Category] = relationship()
    brand: Mapped[Brand] = relationship()
    images: Mapped[list[ProductImage]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="ProductImage.position"
    )
    sizes: Mapped[list[ProductSize]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by="ProductSize.position", back_populates="product"
    )

    __table_args__ = (
        CheckConstraint("price > 0", name="price_positive"),
        CheckConstraint("colour_hex ~ '^#[0-9a-f]{6}$'", name="colour_hex_format"),
        Index("ix_products_active_created", "is_active", "created_at"),
    )


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[UuidPk]
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    storage_key: Mapped[str] = mapped_column(String(255))
    alt: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ProductSize(Base):
    __tablename__ = "product_sizes"

    id: Mapped[UuidPk]
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    size: Mapped[str] = mapped_column(String(16))
    stock: Mapped[int] = mapped_column(default=0)
    position: Mapped[int] = mapped_column(SmallInteger, default=0)

    product: Mapped[Product] = relationship(back_populates="sizes")

    __table_args__ = (
        UniqueConstraint("product_id", "size", name="uq_product_sizes_product_size"),
        CheckConstraint("stock >= 0", name="stock_not_negative"),
    )


class ProductReview(TimestampMixin, Base):
    __tablename__ = "product_reviews"

    id: Mapped[UuidPk]
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    rating: Mapped[int] = mapped_column(SmallInteger)
    comment: Mapped[str] = mapped_column(String(1000), default="")

    __table_args__ = (
        UniqueConstraint("product_id", "user_id", name="uq_product_reviews_product_user"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
    )


class ProductView(Base):
    """Browsing history, one row per user and product. Used only for recommendations."""

    __tablename__ = "product_views"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    view_count: Mapped[int] = mapped_column(default=1)
    last_viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
