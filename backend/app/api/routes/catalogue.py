from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status

from app.api.deps import AdminUser, CurrentUser, Db, OptionalUser, PageNumber, PageSize, get_admin
from app.repositories import products as repo
from app.schemas.catalogue import (
    BrandIn,
    BrandOut,
    CategoryIn,
    CategoryOut,
    FacetsOut,
    ProductCard,
    ProductDetail,
    ProductIn,
    ReviewIn,
    ReviewsOut,
    SortKey,
    StockIn,
)
from app.schemas.common import Page
from app.services import catalogue
from app.services.storage import PUBLIC, get_storage
from app.utils.images import read_upload

router = APIRouter(prefix="/api", tags=["Catalogue"])
admin_only = [Depends(get_admin)]


@router.get("/products")
def list_products(
    db: Db,
    q: Annotated[str | None, Query(max_length=100)] = None,
    category: str | None = None,
    brand: Annotated[list[str] | None, Query()] = None,
    size: Annotated[list[str] | None, Query()] = None,
    colour: Annotated[list[str] | None, Query()] = None,
    style: Annotated[list[str] | None, Query()] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    in_stock: bool = False,
    sort: SortKey = "featured",
    page: PageNumber = 1,
    page_size: PageSize = 12,
) -> Page[ProductCard]:
    """Search and filter. `brand`, `size`, `colour` and `style` can be repeated."""
    filters = repo.ProductFilters(
        q=q,
        category=category,
        brands=brand or [],
        sizes=size or [],
        colours=colour or [],
        styles=style or [],
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
    )
    products, total = repo.list_products(db, filters, sort, page, page_size)
    return Page.build(catalogue.to_cards(db, products), total, page, page_size)


@router.get("/products/facets")
def product_facets(
    db: Db, q: Annotated[str | None, Query(max_length=100)] = None, category: str | None = None
) -> FacetsOut:
    """Filter options and counts for a category or search."""
    return FacetsOut(**repo.facets(db, repo.ProductFilters(q=q, category=category)))


@router.get("/products/{ref}")
def read_product(ref: str, db: Db, user: OptionalUser) -> ProductDetail:
    """`ref` is a product id or slug. A signed-in visit is remembered for recommendations."""
    product = catalogue.require_product(db, ref)
    if user:
        repo.record_view(db, user.id, product.id)
        db.commit()
    return catalogue.to_detail(db, product)


@router.post("/products", status_code=status.HTTP_201_CREATED, dependencies=admin_only, tags=["Admin"])
def create_product(data: ProductIn, db: Db) -> ProductDetail:
    """Add a product with its sizes and stock."""
    return catalogue.to_detail(db, catalogue.save_product(db, data))


@router.put("/products/{product_id}", dependencies=admin_only, tags=["Admin"])
def update_product(product_id: uuid.UUID, data: ProductIn, db: Db) -> ProductDetail:
    """Replace a product's details. Sizes that stay keep their ids."""
    return catalogue.to_detail(db, catalogue.save_product(db, data, product_id))


@router.patch("/products/{product_id}/stock", dependencies=admin_only, tags=["Admin"])
def update_stock(product_id: uuid.UUID, data: StockIn, db: Db) -> ProductDetail:
    """Set the stock of one or more sizes."""
    return catalogue.to_detail(db, catalogue.set_stock(db, product_id, data.sizes))


@router.delete(
    "/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=admin_only, tags=["Admin"]
)
def delete_product(product_id: uuid.UUID, db: Db) -> None:
    """Delete a product and its unused images."""
    catalogue.delete_product(db, product_id)


@router.post(
    "/products/{product_id}/images", status_code=status.HTTP_201_CREATED, dependencies=admin_only, tags=["Admin"]
)
def upload_image(
    product_id: uuid.UUID, image: Annotated[UploadFile, File()], db: Db, alt: Annotated[str, Form(max_length=200)] = ""
) -> ProductDetail:
    """Add a product image. It is converted to a 3:4 WebP."""
    return catalogue.to_detail(db, catalogue.add_image(db, product_id, read_upload(image), alt))


@router.delete("/products/{product_id}/images/{image_id}", dependencies=admin_only, tags=["Admin"])
def delete_image(product_id: uuid.UUID, image_id: uuid.UUID, db: Db) -> ProductDetail:
    """Delete a product image."""
    return catalogue.to_detail(db, catalogue.delete_image(db, product_id, image_id))


@router.get("/products/{ref}/reviews", tags=["Reviews"])
def read_reviews(ref: str, db: Db, user: OptionalUser) -> ReviewsOut:
    """Reviews, the average rating and whether you can write one."""
    return catalogue.list_reviews(db, catalogue.require_product(db, ref), user)


@router.put("/products/{ref}/reviews", tags=["Reviews"])
def write_review(ref: str, data: ReviewIn, user: CurrentUser, db: Db) -> ReviewsOut:
    """Create or replace your review. Requires a delivered order containing the product."""
    product = catalogue.require_product(db, ref)
    catalogue.save_review(db, product, user, data)
    return catalogue.list_reviews(db, product, user)


@router.delete("/products/{ref}/reviews", tags=["Reviews"])
def remove_review(ref: str, user: CurrentUser, db: Db) -> ReviewsOut:
    """Delete your review."""
    product = catalogue.require_product(db, ref)
    catalogue.delete_review(db, product, user)
    return catalogue.list_reviews(db, product, user)


@router.get("/categories")
def read_categories(db: Db) -> list[CategoryOut]:
    """The category tree with product counts."""
    return catalogue.category_tree(db)


@router.post("/categories", status_code=status.HTTP_201_CREATED, tags=["Admin"])
def create_category(data: CategoryIn, _: AdminUser, db: Db) -> list[CategoryOut]:
    """Add a category."""
    catalogue.save_category(db, data)
    return catalogue.category_tree(db)


@router.put("/categories/{category_id}", tags=["Admin"])
def update_category(category_id: uuid.UUID, data: CategoryIn, _: AdminUser, db: Db) -> list[CategoryOut]:
    """Change a category."""
    catalogue.save_category(db, data, category_id)
    return catalogue.category_tree(db)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Admin"])
def delete_category(category_id: uuid.UUID, _: AdminUser, db: Db) -> None:
    """Delete an empty category."""
    catalogue.delete_category(db, category_id)


@router.get("/brands")
def read_brands(db: Db) -> list[BrandOut]:
    """Brands with product counts."""
    return catalogue.list_brands(db)


@router.post("/brands", status_code=status.HTTP_201_CREATED, tags=["Admin"])
def create_brand(data: BrandIn, _: AdminUser, db: Db) -> BrandOut:
    """Add a brand."""
    return catalogue.save_brand(db, data)


@router.put("/brands/{brand_id}", tags=["Admin"])
def update_brand(brand_id: uuid.UUID, data: BrandIn, _: AdminUser, db: Db) -> BrandOut:
    """Change a brand."""
    return catalogue.save_brand(db, data, brand_id)


@router.delete("/brands/{brand_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Admin"])
def delete_brand(brand_id: uuid.UUID, _: AdminUser, db: Db) -> None:
    """Delete a brand that has no products."""
    catalogue.delete_brand(db, brand_id)


@router.get("/media/{key:path}", response_class=Response, tags=["Media"])
def read_media(key: str) -> Response:
    """Product images only. The `public/` prefix is added here, so personal files cannot be addressed."""
    if ".." in key.split("/"):
        key = "missing"
    data = get_storage().get(PUBLIC + key)
    return Response(data, media_type="image/webp", headers={"Cache-Control": "public, max-age=604800"})
