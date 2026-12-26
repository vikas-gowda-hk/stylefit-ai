from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import Db, OptionalUser
from app.schemas.catalogue import OutfitOut, RecommendationItem, RecommendationsOut, TrendingOut
from app.services import catalogue, recommendations

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])
Limit = Annotated[int, Query(ge=1, le=24)]


@router.get("")
def read_recommendations(db: Db, user: OptionalUser, limit: Limit = 8) -> RecommendationsOut:
    """Personal picks when signed in. Everyone else gets popular and new products."""
    return recommendations.for_user(db, user, limit)


@router.get("/trending")
def read_trending(db: Db, limit: Limit = 8) -> TrendingOut:
    """Popular products from the last 30 days, or new arrivals when there is no activity."""
    return recommendations.trending(db, limit)


@router.get("/outfits")
def read_outfits(db: Db, user: OptionalUser, limit: Annotated[int, Query(ge=1, le=4)] = 3) -> list[OutfitOut]:
    """Outfits paired by occasion and colour."""
    return recommendations.outfits(db, user, limit)


@router.get("/similar/{product_ref}")
def read_similar(product_ref: str, db: Db, limit: Limit = 6) -> list[RecommendationItem]:
    """Products similar to this one, each with a reason."""
    return recommendations.similar_to(db, catalogue.require_product(db, product_ref), limit)
