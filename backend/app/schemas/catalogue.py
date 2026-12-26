from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, field_validator

from app.models.catalogue import GarmentArea
from app.schemas.common import ApiModel, InputModel, Money

SortKey = Literal["featured", "newest", "price_asc", "price_desc", "name"]
Slug = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=80)]


class BrandOut(ApiModel):
    id: uuid.UUID
    slug: str
    name: str
    description: str
    product_count: int = 0


class CategoryRef(ApiModel):
    slug: str
    name: str
    audience: str


class CategoryOut(ApiModel):
    id: uuid.UUID
    slug: str
    name: str
    garment_area: GarmentArea | None
    product_count: int = 0
    children: list[CategoryOut] = []


class Colour(ApiModel):
    name: str
    hex: str


class SizeOut(ApiModel):
    id: uuid.UUID
    size: str
    stock: int


class RatingOut(ApiModel):
    average: float
    count: int


class ImageOut(ApiModel):
    id: uuid.UUID
    url: str
    alt: str


class ProductCard(ApiModel):
    id: uuid.UUID
    slug: str
    name: str
    brand: str
    brand_slug: str
    category: CategoryRef
    price: Money
    colour: Colour
    sizes: list[SizeOut]
    in_stock: bool
    garment_area: GarmentArea
    image: str | None
    hover_image: str | None
    rating: RatingOut | None


class VariantOut(ApiModel):
    slug: str
    colour: Colour
    image: str | None
    in_stock: bool


class ProductDetail(ProductCard):
    description: str
    material: str
    fit: str
    care: str
    styles: list[str]
    style_code: str | None
    images: list[ImageOut]
    variants: list[VariantOut]
    is_active: bool
    is_featured: bool


class Facet(ApiModel):
    value: str
    label: str
    count: int
    hex: str | None = None


class FacetsOut(ApiModel):
    brands: list[Facet]
    sizes: list[Facet]
    colours: list[Facet]
    min_price: Money
    max_price: Money


class SizeIn(InputModel):
    size: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=16)]
    stock: int = Field(ge=0, le=100_000)


class ProductIn(InputModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=140)]
    brand_id: uuid.UUID
    category_id: uuid.UUID
    price: Decimal = Field(gt=0, le=1_000_000, decimal_places=2)
    colour_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    colour_hex: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^#[0-9A-Fa-f]{6}$")]
    material: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
    fit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)] = "Regular"
    care: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=4000)]
    styles: list[
        Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=32)]
    ] = Field(default_factory=list, max_length=10)
    style_code: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] | None = None
    garment_area: GarmentArea
    is_featured: bool = False
    is_active: bool = True
    sizes: list[SizeIn] = Field(min_length=1, max_length=20)

    @field_validator("sizes")
    @classmethod
    def _unique_sizes(cls, value: list[SizeIn]) -> list[SizeIn]:
        if len({s.size.lower() for s in value}) != len(value):
            raise ValueError("Each size can appear only once.")
        return value


class StockIn(InputModel):
    sizes: list[SizeIn] = Field(min_length=1, max_length=20)


class CategoryIn(InputModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    slug: Slug
    parent_id: uuid.UUID | None = None
    garment_area: GarmentArea | None = None
    sort_order: int = Field(0, ge=0, le=1000)


class BrandIn(InputModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    slug: Slug
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class ReviewIn(InputModel):
    rating: int = Field(ge=1, le=5)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""


class ReviewOut(ApiModel):
    id: uuid.UUID
    author: str
    rating: int
    comment: str
    created_at: datetime
    is_mine: bool = False


class ReviewsOut(ApiModel):
    items: list[ReviewOut]
    rating: RatingOut | None
    can_review: bool


class RecommendationItem(ApiModel):
    product: ProductCard
    reason: str


class RecommendationsOut(ApiModel):
    """`personalised` is false when there is no preference or activity to work from yet."""

    personalised: bool
    items: list[RecommendationItem]


class TrendingOut(ApiModel):
    """`basis` says honestly whether the list reflects shopper activity or just new arrivals."""

    basis: Literal["activity", "newest"]
    items: list[ProductCard]


class OutfitOut(ApiModel):
    title: str
    reason: str
    items: list[ProductCard]
    total: Money
