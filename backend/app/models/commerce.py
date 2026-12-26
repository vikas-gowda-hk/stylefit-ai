"""Cart, wishlist and orders."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, UuidPk, enum_column
from app.models.catalogue import Product, ProductSize


class OrderStatus(enum.StrEnum):
    PLACED = "placed"
    PACKED = "packed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class PaymentMethod(enum.StrEnum):
    MOCK_CARD = "mock_card"
    CASH_ON_DELIVERY = "cash_on_delivery"


class PaymentStatus(enum.StrEnum):
    PENDING = "pending"
    PAID = "paid"
    REFUNDED = "refunded"
    VOID = "void"


class CartItem(TimestampMixin, Base):
    __tablename__ = "cart_items"

    id: Mapped[UuidPk]
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    product_size_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("product_sizes.id", ondelete="CASCADE"), index=True)
    quantity: Mapped[int] = mapped_column(default=1)

    product_size: Mapped[ProductSize] = relationship()

    __table_args__ = (
        UniqueConstraint("user_id", "product_size_id", name="uq_cart_items_user_size"),
        CheckConstraint("quantity BETWEEN 1 AND 10", name="quantity_range"),
    )


class WishlistItem(Base):
    __tablename__ = "wishlists"

    id: Mapped[UuidPk]
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    product: Mapped[Product] = relationship()

    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_wishlists_user_product"),)


class Order(TimestampMixin, Base):
    """The delivery address is copied onto the order so later edits never rewrite history."""

    __tablename__ = "orders"

    id: Mapped[UuidPk]
    number: Mapped[int] = mapped_column(Integer, Identity(start=10001), unique=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[OrderStatus] = mapped_column(enum_column(OrderStatus, "order_status"), default=OrderStatus.PLACED)
    payment_method: Mapped[PaymentMethod] = mapped_column(enum_column(PaymentMethod, "payment_method"))
    payment_status: Mapped[PaymentStatus] = mapped_column(enum_column(PaymentStatus, "payment_status"))
    payment_reference: Mapped[str | None] = mapped_column(String(64))
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    shipping_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    ship_name: Mapped[str] = mapped_column(String(120))
    ship_phone: Mapped[str] = mapped_column(String(20))
    ship_line1: Mapped[str] = mapped_column(String(200))
    ship_line2: Mapped[str | None] = mapped_column(String(200))
    ship_city: Mapped[str] = mapped_column(String(80))
    ship_state: Mapped[str] = mapped_column(String(80))
    ship_pincode: Mapped[str] = mapped_column(String(6))

    items: Mapped[list[OrderItem]] = relationship(cascade="all, delete-orphan", passive_deletes=True)

    __table_args__ = (
        CheckConstraint("total = subtotal + shipping_fee", name="total_adds_up"),
        Index("ix_orders_user_created", "user_id", "created_at"),
        Index("ix_orders_status", "status"),
    )


class OrderItem(Base):
    """Product details are copied at purchase time; `product_id` may later become null."""

    __tablename__ = "order_items"

    id: Mapped[UuidPk]
    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), index=True)
    product_name: Mapped[str] = mapped_column(String(140))
    brand_name: Mapped[str] = mapped_column(String(80))
    colour_name: Mapped[str] = mapped_column(String(40))
    size: Mapped[str] = mapped_column(String(16))
    image_key: Mapped[str | None] = mapped_column(String(255))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    quantity: Mapped[int]

    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)
