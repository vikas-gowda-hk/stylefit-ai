from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from app.models.commerce import OrderStatus, PaymentMethod, PaymentStatus
from app.schemas.catalogue import ProductCard
from app.schemas.common import ApiModel, InputModel, Money
from app.schemas.user import AddressIn


class CartAddIn(InputModel):
    product_size_id: uuid.UUID
    quantity: int = Field(1, ge=1, le=10)


class CartUpdateIn(InputModel):
    quantity: int | None = Field(None, ge=1, le=10)
    product_size_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _something_to_change(self) -> CartUpdateIn:
        if self.quantity is None and self.product_size_id is None:
            raise ValueError("Send a quantity or a size to change.")
        return self


class CartItemOut(ApiModel):
    id: uuid.UUID
    product: ProductCard
    product_size_id: uuid.UUID
    size: str
    quantity: int
    available: int
    line_total: Money
    problem: str | None = None


class CartOut(ApiModel):
    items: list[CartItemOut]
    item_count: int
    subtotal: Money
    shipping_fee: Money
    total: Money
    free_shipping_threshold: Money
    can_checkout: bool


class WishlistAddIn(InputModel):
    product_id: uuid.UUID


class OrderCreateIn(InputModel):
    """Use a saved address or send a new one, never both."""

    address_id: uuid.UUID | None = None
    address: AddressIn | None = None
    save_address: bool = False
    payment_method: PaymentMethod
    mock_payment_token: Literal["mock_approve", "mock_decline"] | None = None

    @model_validator(mode="after")
    def _one_address(self) -> OrderCreateIn:
        if (self.address_id is None) == (self.address is None):
            raise ValueError("Choose a saved address or enter a new one.")
        return self


class OrderItemOut(ApiModel):
    id: uuid.UUID
    product_id: uuid.UUID | None
    product_name: str
    brand_name: str
    colour_name: str
    size: str
    image: str | None
    unit_price: Money
    quantity: int
    line_total: Money


class ShippingAddress(ApiModel):
    full_name: str
    phone: str
    line1: str
    line2: str | None
    city: str
    state: str
    pincode: str


class OrderOut(ApiModel):
    id: uuid.UUID
    number: str
    status: OrderStatus
    payment_method: PaymentMethod
    payment_status: PaymentStatus
    payment_reference: str | None
    is_mock_payment: bool
    subtotal: Money
    shipping_fee: Money
    total: Money
    item_count: int
    address: ShippingAddress
    items: list[OrderItemOut]
    can_cancel: bool
    next_statuses: list[OrderStatus]
    created_at: datetime
    updated_at: datetime
    customer_email: str | None = None


class OrderStatusIn(InputModel):
    status: OrderStatus
