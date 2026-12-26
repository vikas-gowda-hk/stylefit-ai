"""Loads the sample catalogue. Safe to run repeatedly: existing rows are left alone."""

from __future__ import annotations

import uuid
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT
from app.models import Brand, Category, GarmentArea, Product, ProductImage, ProductSize
from app.seed.catalogue import BRANDS, CATEGORY_TREE, COLOURS, PRODUCTS, product_slug
from app.services.storage import get_storage

ASSETS: Path = BACKEND_ROOT / "seed_assets" / "products"
VIEWS = (("front", "front view"), ("back", "back view"), ("detail", "fabric close-up"))


def _stock(product_index: int, size_index: int) -> int:
    """Repeatable, varied stock levels, including a few low and sold-out sizes for testing."""
    value = (product_index * 7 + size_index * 5) % 23
    return 0 if value == 0 else value if value < 4 else value + 6


def seed_catalogue(db: Session) -> dict[str, int]:
    created = {"categories": 0, "brands": 0, "products": 0}
    categories = {c.slug: c for c in db.scalars(select(Category))}
    for order, (slug, name, children) in enumerate(CATEGORY_TREE):
        parent = categories.get(slug)
        if parent is None:
            parent = categories[slug] = Category(id=uuid.uuid4(), slug=slug, name=name, sort_order=order)
            db.add(parent)
            created["categories"] += 1
        for position, (child, label, area) in enumerate(children):
            key = f"{slug}-{child}"
            if key not in categories:
                categories[key] = Category(
                    id=uuid.uuid4(),
                    slug=key,
                    name=label,
                    parent=parent,
                    garment_area=GarmentArea(area),
                    sort_order=position,
                )
                db.add(categories[key])
                created["categories"] += 1
    brands = {b.slug: b for b in db.scalars(select(Brand))}
    for slug, name, description in BRANDS:
        if slug not in brands:
            brands[slug] = Brand(id=uuid.uuid4(), slug=slug, name=name, description=description)
            db.add(brands[slug])
            created["brands"] += 1
    db.flush()

    storage, existing = get_storage(), set(db.scalars(select(Product.slug)))
    for index, item in enumerate(PRODUCTS):
        slug = product_slug(item)
        if slug in existing:
            continue
        category = categories[item["category"]]
        product = Product(
            slug=slug,
            name=item["name"],
            style_code=item["style"],
            category=category,
            brand=brands[item["brand"]],
            price=Decimal(item["price"]),
            colour_name=item["colour"],
            colour_hex=COLOURS[item["colour"]],
            material=item["material"],
            fit=item["fit"],
            care=item["care"],
            description=item["description"],
            styles=item["styles"],
            garment_area=GarmentArea(item["area"] or category.garment_area),
            is_featured=item["featured"],
            sizes=[ProductSize(size=s, position=i, stock=_stock(index, i)) for i, s in enumerate(item["sizes"])],
        )
        for position, (view, label) in enumerate(VIEWS):
            source = ASSETS / f"{slug}-{view}.webp"
            key = f"public/products/seed/{source.name}"
            storage.put(key, source.read_bytes(), "image/webp")
            product.images.append(
                ProductImage(storage_key=key, alt=f"{item['name']} in {item['colour']}, {label}", position=position)
            )
        db.add(product)
        created["products"] += 1
    db.commit()
    return created
