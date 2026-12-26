"""Product presentation, reviews and catalogue administration."""

from __future__ import annotations

import uuid

from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, InvalidInputError, NotFoundError
from app.models import Brand, Category, OrderItem, Product, ProductImage, ProductReview, ProductSize, User
from app.repositories import products as repo
from app.schemas.catalogue import (
    BrandIn,
    BrandOut,
    CategoryIn,
    CategoryOut,
    CategoryRef,
    Colour,
    ImageOut,
    ProductCard,
    ProductDetail,
    ProductIn,
    RatingOut,
    ReviewIn,
    ReviewOut,
    ReviewsOut,
    SizeIn,
    SizeOut,
    VariantOut,
)
from app.services.storage import get_storage, media_url
from app.utils.images import product_webp

Ratings = dict[uuid.UUID, tuple[float, int]]


def to_card(product: Product, ratings: Ratings | None = None) -> ProductCard:
    return ProductCard(**_card_fields(product, ratings or {}))


def to_cards(db: Session, products: list[Product]) -> list[ProductCard]:
    ratings = repo.ratings(db, [p.id for p in products])
    return [to_card(p, ratings) for p in products]


def _card_fields(product: Product, ratings: Ratings) -> dict:
    images = [media_url(i.storage_key) for i in product.images]
    rating = ratings.get(product.id)
    audience = product.category.parent or product.category
    return {
        "id": product.id,
        "slug": product.slug,
        "name": product.name,
        "brand": product.brand.name,
        "brand_slug": product.brand.slug,
        "category": CategoryRef(slug=product.category.slug, name=product.category.name, audience=audience.slug),
        "price": product.price,
        "colour": Colour(name=product.colour_name, hex=product.colour_hex),
        "sizes": [SizeOut.model_validate(s) for s in product.sizes],
        "in_stock": any(s.stock > 0 for s in product.sizes),
        "garment_area": product.garment_area,
        "image": images[0] if images else None,
        "hover_image": images[1] if len(images) > 1 else None,
        "rating": RatingOut(average=rating[0], count=rating[1]) if rating else None,
    }


def to_detail(db: Session, product: Product) -> ProductDetail:
    return ProductDetail(
        **_card_fields(product, repo.ratings(db, [product.id])),
        description=product.description,
        material=product.material,
        fit=product.fit,
        care=product.care,
        styles=product.styles,
        style_code=product.style_code,
        is_active=product.is_active,
        is_featured=product.is_featured,
        images=[ImageOut(id=i.id, url=media_url(i.storage_key), alt=i.alt) for i in product.images],
        variants=[
            VariantOut(
                slug=v.slug,
                colour=Colour(name=v.colour_name, hex=v.colour_hex),
                image=media_url(v.images[0].storage_key) if v.images else None,
                in_stock=any(s.stock for s in v.sizes),
            )
            for v in repo.variants(db, product)
        ],
    )


def require_product(db: Session, ref: str | uuid.UUID, include_inactive: bool = False) -> Product:
    product = repo.get_by_ref(db, str(ref), include_inactive)
    if product is None:
        raise NotFoundError("This product is no longer available.")
    return product


# ---------------------------------------------------------------- categories and brands


def category_tree(db: Session) -> list[CategoryOut]:
    counts = repo.counts_by_category(db)
    categories = list(db.scalars(select(Category).order_by(Category.sort_order, Category.name)))

    def build(node: Category) -> CategoryOut:
        children = [build(c) for c in categories if c.parent_id == node.id]
        return CategoryOut(
            id=node.id,
            slug=node.slug,
            name=node.name,
            garment_area=node.garment_area,
            children=children,
            product_count=counts.get(node.id, 0) + sum(c.product_count for c in children),
        )

    return [build(c) for c in categories if c.parent_id is None]


def list_brands(db: Session) -> list[BrandOut]:
    counts = repo.counts_by_brand(db)
    return [
        BrandOut(id=b.id, slug=b.slug, name=b.name, description=b.description, product_count=counts.get(b.id, 0))
        for b in db.scalars(select(Brand).order_by(Brand.name))
    ]


def _commit_unique(db: Session, message: str) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(message) from exc


def save_category(db: Session, data: CategoryIn, category_id: uuid.UUID | None = None) -> Category:
    category = _require(db, Category, category_id, "Category") if category_id else Category()
    if data.parent_id:
        parent = db.get(Category, data.parent_id)
        if parent is None or parent.parent_id is not None or parent.id == category_id:
            raise InvalidInputError(
                "Choose a top-level category as the parent.", fields={"parent_id": "Choose a top-level category."}
            )
        if category_id and db.scalar(select(exists().where(Category.parent_id == category_id))):
            raise InvalidInputError("A category with subcategories cannot be moved under another one.")
    for name, value in data.model_dump().items():
        setattr(category, name, value)
    db.add(category)
    _commit_unique(db, "Another category already uses this slug.")
    return category


def save_brand(db: Session, data: BrandIn, brand_id: uuid.UUID | None = None) -> Brand:
    brand = _require(db, Brand, brand_id, "Brand") if brand_id else Brand()
    for name, value in data.model_dump().items():
        setattr(brand, name, value)
    db.add(brand)
    _commit_unique(db, "Another brand already uses this name or slug.")
    return brand


def delete_category(db: Session, category_id: uuid.UUID) -> None:
    db.delete(_require(db, Category, category_id, "Category"))
    _commit_unique(db, "Move or delete the products and subcategories in this category first.")


def delete_brand(db: Session, brand_id: uuid.UUID) -> None:
    db.delete(_require(db, Brand, brand_id, "Brand"))
    _commit_unique(db, "Move or delete this brand's products first.")


def _require[T](db: Session, model: type[T], entity_id: uuid.UUID, label: str) -> T:
    entity = db.get(model, entity_id)
    if entity is None:
        raise NotFoundError(f"{label} not found.")
    return entity


# ---------------------------------------------------------------- product administration


def _slugify(text: str) -> str:
    return "-".join(
        "".join(ch if ch.isascii() and ch.isalnum() else " " for ch in text.lower().replace("&", " and ")).split()
    )


def _unique_slug(db: Session, base: str) -> str:
    slug, n = base[:150], 2
    while db.scalar(select(exists().where(Product.slug == slug))):
        slug, n = f"{base[:145]}-{n}", n + 1
    return slug


def _apply_sizes(product: Product, sizes: list[SizeIn]) -> None:
    """Update sizes in place so carts that point at a kept size stay valid."""
    current = {s.size: s for s in product.sizes}
    wanted = {s.size for s in sizes}
    for size in [s for s in product.sizes if s.size not in wanted]:
        product.sizes.remove(size)
    for position, item in enumerate(sizes):
        row = current.get(item.size)
        if row is None:
            product.sizes.append(ProductSize(size=item.size, stock=item.stock, position=position))
        else:
            row.stock, row.position = item.stock, position


def save_product(db: Session, data: ProductIn, product_id: uuid.UUID | None = None) -> Product:
    category = _require(db, Category, data.category_id, "Category")
    if category.parent_id is None:
        raise InvalidInputError(
            "Choose a specific category, not a whole department.", fields={"category_id": "Choose a specific category."}
        )
    _require(db, Brand, data.brand_id, "Brand")
    if product_id:
        product = require_product(db, product_id, include_inactive=True)
    else:
        audience = category.slug.split("-")[0]
        product = Product(
            slug=_unique_slug(db, _slugify(f"{audience} {data.name} {data.colour_name}") or uuid.uuid4().hex)
        )
    for name, value in data.model_dump(exclude={"sizes"}).items():
        setattr(product, name, value)
    _apply_sizes(product, data.sizes)
    db.add(product)
    db.commit()
    db.expire_all()
    return require_product(db, product.id, include_inactive=True)


def set_stock(db: Session, product_id: uuid.UUID, sizes: list[SizeIn]) -> Product:
    product = require_product(db, product_id, include_inactive=True)
    rows = {
        s.size: s for s in db.scalars(select(ProductSize).where(ProductSize.product_id == product.id).with_for_update())
    }
    for item in sizes:
        if item.size not in rows:
            raise InvalidInputError(f"This product has no size {item.size}.")
        rows[item.size].stock = item.stock
    db.commit()
    return product


def add_image(db: Session, product_id: uuid.UUID, data: bytes, alt: str) -> Product:
    product = require_product(db, product_id, include_inactive=True)
    if len(product.images) >= 8:
        raise InvalidInputError("A product can have up to 8 images. Delete one first.")
    key = f"public/products/{product.id}/{uuid.uuid4().hex}.webp"
    get_storage().put(key, product_webp(data), "image/webp")
    position = max((i.position for i in product.images), default=-1) + 1
    product.images.append(
        ProductImage(storage_key=key, alt=alt or f"{product.name} in {product.colour_name}", position=position)
    )
    db.commit()
    return product


def _delete_unused_image(db: Session, key: str) -> None:
    """Order history keeps showing the picture that was bought, so referenced files stay."""
    in_orders = db.scalar(select(exists().where(OrderItem.image_key == key)))
    in_products = db.scalar(select(exists().where(ProductImage.storage_key == key)))
    if not in_orders and not in_products:
        get_storage().delete(key)


def delete_image(db: Session, product_id: uuid.UUID, image_id: uuid.UUID) -> Product:
    product = require_product(db, product_id, include_inactive=True)
    image = next((i for i in product.images if i.id == image_id), None)
    if image is None:
        raise NotFoundError("Image not found.")
    product.images.remove(image)
    db.commit()
    _delete_unused_image(db, image.storage_key)
    return product


def delete_product(db: Session, product_id: uuid.UUID) -> None:
    product = require_product(db, product_id, include_inactive=True)
    keys = [i.storage_key for i in product.images]
    db.delete(product)
    db.commit()
    for key in keys:
        _delete_unused_image(db, key)


# ---------------------------------------------------------------- reviews


def _can_review(db: Session, product_id: uuid.UUID, user: User | None) -> bool:
    return user is not None and repo.has_purchased(db, user.id, product_id)


def list_reviews(db: Session, product: Product, user: User | None, limit: int = 50) -> ReviewsOut:
    rows = db.execute(
        select(ProductReview, User.full_name)
        .join(User, User.id == ProductReview.user_id)
        .where(ProductReview.product_id == product.id)
        .order_by(ProductReview.created_at.desc())
        .limit(limit)
    ).all()
    rating = repo.ratings(db, [product.id]).get(product.id)
    return ReviewsOut(
        items=[
            ReviewOut(
                id=r.id,
                author=_short_name(name),
                rating=r.rating,
                comment=r.comment,
                created_at=r.created_at,
                is_mine=user is not None and r.user_id == user.id,
            )
            for r, name in rows
        ],
        rating=RatingOut(average=rating[0], count=rating[1]) if rating else None,
        can_review=_can_review(db, product.id, user),
    )


def _short_name(full_name: str) -> str:
    first, *rest = full_name.split()
    return f"{first} {rest[-1][0]}." if rest else first


def save_review(db: Session, product: Product, user: User, data: ReviewIn) -> None:
    if not _can_review(db, product.id, user):
        raise ForbiddenError("You can review a product once your order for it has been delivered.")
    review = db.scalar(
        select(ProductReview).where(ProductReview.product_id == product.id, ProductReview.user_id == user.id)
    )
    review = review or ProductReview(product_id=product.id, user_id=user.id)
    review.rating, review.comment, review.updated_at = data.rating, data.comment, func.now()
    db.add(review)
    db.commit()


def delete_review(db: Session, product: Product, user: User) -> None:
    review = db.scalar(
        select(ProductReview).where(ProductReview.product_id == product.id, ProductReview.user_id == user.id)
    )
    if review is None:
        raise NotFoundError("You have not reviewed this product.")
    db.delete(review)
    db.commit()
