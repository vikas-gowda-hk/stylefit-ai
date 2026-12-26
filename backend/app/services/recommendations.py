"""Loads shopper signals and the catalogue, then asks the engine for a ranking."""

from __future__ import annotations

import threading
import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models import CartItem, Order, OrderItem, OrderStatus, Product, ProductSize, ProductView, User, WishlistItem
from app.repositories import products as repo
from app.schemas.catalogue import OutfitOut, RecommendationItem, RecommendationsOut, TrendingOut
from app.services import catalogue, users
from app.services.recommendation_engine import Item, RecommendationEngine, Scored, Shopper, build_outfits

HALF_LIFE_DAYS = 14.0
WEIGHTS = {"order": 4.0, "cart": 3.0, "wishlist": 3.0}

_lock = threading.Lock()
_cache: tuple[tuple, RecommendationEngine] | None = None


def _to_item(p: Product) -> Item:
    audience = (p.category.parent or p.category).slug
    return Item(
        id=p.id,
        name=p.name,
        category=p.category.slug,
        category_name=p.category.name,
        audience=audience,
        brand=p.brand.slug,
        brand_name=p.brand.name,
        colour=p.colour_name,
        colour_hex=p.colour_hex,
        fit=p.fit,
        area=p.garment_area.value,
        styles=tuple(p.styles),
        text=f"{p.name} {p.material} {p.description}",
        price=float(p.price),
        style_code=p.style_code,
        sizes_in_stock=frozenset(s.size for s in p.sizes if s.stock > 0),
        featured=p.is_featured,
    )


def get_engine_for(db: Session) -> RecommendationEngine:
    """Reuse the fitted model until a product or its availability changes."""
    global _cache
    version = (
        *db.execute(select(func.count(), func.max(Product.updated_at)).where(Product.is_active)).one(),
        db.scalar(select(func.count()).select_from(ProductSize).where(ProductSize.stock > 0)),
    )
    with _lock:
        if _cache is None or _cache[0] != version:
            products = db.scalars(
                repo.with_details(select(Product)).where(Product.is_active).order_by(Product.id)
            ).all()
            _cache = (version, RecommendationEngine([_to_item(p) for p in products]))
        return _cache[1]


def load_shopper(db: Session, user: User) -> Shopper:
    preferences, now = users.get_preferences(db, user.id), utcnow()
    shopper = Shopper(
        styles=set(preferences.styles),
        colours=set(preferences.colours),
        brands=set(preferences.brands),
        categories=set(preferences.categories),
        size=user.profile.preferred_size,
        audience=user.profile.shopping_for,
    )

    def add(product_id: uuid.UUID | None, weight: float, when) -> None:
        if product_id is not None:
            age = max(0.0, (now - when).total_seconds() / 86400)
            shopper.signals[product_id] = shopper.signals.get(product_id, 0.0) + weight * 0.5 ** (age / HALF_LIFE_DAYS)

    for product_id, when in db.execute(
        select(OrderItem.product_id, Order.created_at)
        .join(Order)
        .where(Order.user_id == user.id, Order.status != OrderStatus.CANCELLED)
    ):
        add(product_id, WEIGHTS["order"], when)
        shopper.exclude.add(product_id)
    for product_id, when in db.execute(
        select(ProductSize.product_id, CartItem.updated_at).join(CartItem).where(CartItem.user_id == user.id)
    ):
        add(product_id, WEIGHTS["cart"], when)
        shopper.exclude.add(product_id)
    for product_id, when in db.execute(
        select(WishlistItem.product_id, WishlistItem.created_at).where(WishlistItem.user_id == user.id)
    ):
        add(product_id, WEIGHTS["wishlist"], when)
    for product_id, count, when in db.execute(
        select(ProductView.product_id, ProductView.view_count, ProductView.last_viewed_at)
        .where(ProductView.user_id == user.id)
        .order_by(ProductView.last_viewed_at.desc())
        .limit(60)
    ):
        add(product_id, min(2.0, 0.75 + 0.25 * count), when)
    return shopper


def _present(db: Session, scored: list[Scored]) -> list[RecommendationItem]:
    cards = {c.id: c for c in catalogue.to_cards(db, repo.get_many(db, [s.item.id for s in scored]))}
    return [RecommendationItem(product=cards[s.item.id], reason=s.reason) for s in scored if s.item.id in cards]


def for_user(db: Session, user: User | None, limit: int) -> RecommendationsOut:
    shopper = load_shopper(db, user) if user else Shopper()
    scored = get_engine_for(db).recommend(shopper, repo.activity_scores(db), limit)
    return RecommendationsOut(personalised=shopper.has_preferences or bool(shopper.signals), items=_present(db, scored))


def similar_to(db: Session, product: Product, limit: int) -> list[RecommendationItem]:
    return _present(db, get_engine_for(db).similar(product.id, limit))


def trending(db: Session, limit: int) -> TrendingOut:
    scores = repo.activity_scores(db)
    top = sorted(scores, key=lambda pid: (-scores[pid], str(pid)))[:limit]
    if len(top) >= min(4, limit):
        return TrendingOut(basis="activity", items=catalogue.to_cards(db, repo.get_many(db, top)))
    newest, _ = repo.list_products(db, repo.ProductFilters(in_stock=True), "featured", 1, limit)
    return TrendingOut(basis="newest", items=catalogue.to_cards(db, newest))


def outfits(db: Session, user: User | None, limit: int) -> list[OutfitOut]:
    shopper = load_shopper(db, user) if user else Shopper()
    engine = get_engine_for(db)
    ranked = engine.recommend(shopper, repo.activity_scores(db), limit=len(engine.items))
    result = []
    for outfit in build_outfits(ranked, shopper.audience, limit):
        cards = catalogue.to_cards(db, repo.get_many(db, [i.id for i in outfit.items]))
        if cards:
            result.append(
                OutfitOut(
                    title=outfit.title,
                    reason=outfit.reason,
                    items=cards,
                    total=sum((c.price for c in cards), Decimal(0)),
                )
            )
    return result
