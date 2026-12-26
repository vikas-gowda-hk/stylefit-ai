"""Importing this package registers every table on `Base.metadata`."""

from app.models.catalogue import (
    Brand,
    Category,
    GarmentArea,
    Product,
    ProductImage,
    ProductReview,
    ProductSize,
    ProductView,
)
from app.models.commerce import CartItem, Order, OrderItem, OrderStatus, PaymentMethod, PaymentStatus, WishlistItem
from app.models.tryon import TryOnResult, TryOnSession, TryOnStatus, TryOnUsage
from app.models.user import (
    AccountToken,
    Address,
    PreferenceKind,
    RefreshToken,
    TokenPurpose,
    User,
    UserPreference,
    UserProfile,
    UserRole,
)

__all__ = [
    "AccountToken",
    "Address",
    "Brand",
    "CartItem",
    "Category",
    "GarmentArea",
    "Order",
    "OrderItem",
    "OrderStatus",
    "PaymentMethod",
    "PaymentStatus",
    "PreferenceKind",
    "Product",
    "ProductImage",
    "ProductReview",
    "ProductSize",
    "ProductView",
    "RefreshToken",
    "TokenPurpose",
    "TryOnResult",
    "TryOnSession",
    "TryOnStatus",
    "TryOnUsage",
    "User",
    "UserPreference",
    "UserProfile",
    "UserRole",
    "WishlistItem",
]
