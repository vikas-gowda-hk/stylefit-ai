import uuid

import pytest

from app.seed.seeder import seed_catalogue
from app.services.recommendation_engine import Item, RecommendationEngine, Shopper, build_outfits, colours_match


def item(
    name,
    category="men-t-shirts",
    area="upper_body",
    styles=("casual",),
    brand="nool",
    colour="Navy",
    hex_="#22305f",
    price=800.0,
    sizes=("M",),
    style_code=None,
    audience="men",
) -> Item:
    return Item(
        id=uuid.uuid5(uuid.NAMESPACE_DNS, name + colour),
        name=name,
        category=category,
        category_name=category.split("-", 1)[1].title(),
        audience=audience,
        brand=brand,
        brand_name=brand.title(),
        colour=colour,
        colour_hex=hex_,
        fit="Regular",
        area=area,
        styles=styles,
        text=f"{name} {' '.join(styles)}",
        price=price,
        style_code=style_code,
        sizes_in_stock=frozenset(sizes),
    )


@pytest.fixture
def items() -> dict[str, Item]:
    catalogue = [
        item("Plain Tee"),
        item("Striped Tee"),
        item("Pocket Tee", brand="tarka"),
        item("Oxford Shirt", "men-shirts", styles=("smart",), brand="marrow"),
        item("Blue Jeans", "men-jeans", "lower_body"),
        item("Chinos", "men-trousers", "lower_body", ("smart",), "marrow", "Sand", "#b59b74"),
        item("Blazer", "men-jackets", styles=("smart",), brand="marrow"),
        item("Sold Out Tee", sizes=()),
        item("Day Dress", "women-dresses", "full_body", ("party",), "sanje", audience="women"),
    ]
    return {i.name: i for i in catalogue}


def ranked_names(engine, shopper, popularity=None, limit=20):
    return [s.item.name for s in engine.recommend(shopper, popularity or {}, limit)]


def test_similar_products_put_the_same_type_first(items):
    engine = RecommendationEngine(list(items.values()))
    names = [s.item.name for s in engine.similar(items["Plain Tee"].id, 5)]
    assert set(names[:2]) == {"Striped Tee", "Pocket Tee"}
    assert "Sold Out Tee" not in names and "Day Dress" not in names and "Plain Tee" not in names


def test_an_empty_profile_still_gets_results(items):
    engine = RecommendationEngine(list(items.values()))
    results = engine.recommend(Shopper(), {}, 5)
    assert len(results) == 5 and all(r.reason for r in results)


def test_preferences_drive_ranking_and_explanation(items):
    engine = RecommendationEngine(list(items.values()))
    best = engine.recommend(Shopper(styles={"smart"}, brands={"marrow"}, audience="men"), {}, 3)
    assert {b.item.name for b in best} == {"Oxford Shirt", "Chinos", "Blazer"}
    assert best[0].reason == "Matches your smart style"


def test_behaviour_drives_ranking(items):
    engine = RecommendationEngine(list(items.values()))
    results = engine.recommend(
        Shopper(signals={items["Oxford Shirt"].id: 3.0}, exclude={items["Oxford Shirt"].id}), {}, 3
    )
    assert results[0].item.brand == "marrow" and results[0].reason == "Similar to Oxford Shirt"


def test_audience_stock_and_exclusions_are_respected(items):
    engine = RecommendationEngine(list(items.values()))
    names = ranked_names(engine, Shopper(audience="women"))
    assert names == ["Day Dress"]
    assert "Plain Tee" not in ranked_names(engine, Shopper(exclude={items["Plain Tee"].id}))


def test_popularity_breaks_ties(items):
    engine = RecommendationEngine(list(items.values()))
    assert ranked_names(engine, Shopper(), {items["Blue Jeans"].id: 9.0})[0] == "Blue Jeans"


def test_only_one_colour_of_a_style_is_shown():
    engine = RecommendationEngine(
        [item("Tee", colour=c, style_code="T") for c in ("Navy", "White", "Rust")]
        + [item("Jeans", "men-jeans", "lower_body")]
    )
    assert sorted(ranked_names(engine, Shopper())) == ["Jeans", "Tee"]


def test_colour_rules():
    assert colours_match("#22305f", "#b3263e"), "navy is neutral"
    assert colours_match("#dd7a2c", "#e2a326"), "neighbouring hues"
    assert not colours_match("#b3263e", "#2f9b52"), "red with green"


def test_outfits_pair_a_top_with_a_bottom(items):
    engine = RecommendationEngine(list(items.values()))
    outfits = build_outfits(engine.recommend(Shopper(audience="men"), {}, 20), "men")
    office = next(o for o in outfits if o.title == "Office ready")
    assert [i.name for i in office.items] == ["Oxford Shirt", "Chinos", "Blazer"]
    used = [i.id for o in outfits for i in o.items]
    assert len(used) == len(set(used))


def test_empty_catalogue(client):
    assert client.get("/api/recommendations").json() == {"personalised": False, "items": []}
    assert client.get("/api/recommendations/trending").json() == {"basis": "newest", "items": []}
    assert client.get("/api/recommendations/outfits").json() == []


def test_api_personalises_after_activity(client, auth, shop):
    assert client.get("/api/recommendations", headers=auth).json()["personalised"] is False
    client.put("/api/users/me/preferences", headers=auth, json={"brands": ["sanje"]})
    body = client.get("/api/recommendations", headers=auth).json()
    assert body["personalised"] is True
    assert body["items"][0]["reason"] == "From Sanje, one of your brands"


def test_trending_is_honest_about_its_basis(client, auth, shop):
    assert client.get("/api/recommendations/trending").json()["basis"] == "newest"
    for product in (shop.tee, shop.polo, shop.denim, shop.dress):
        client.post("/api/wishlist", headers=auth, json={"product_id": str(product.id)})
    assert client.get("/api/recommendations/trending").json()["basis"] == "activity"


def test_sample_catalogue_seeds_once_and_recommends(client, db):
    assert seed_catalogue(db)["products"] == 60
    assert seed_catalogue(db) == {"categories": 0, "brands": 0, "products": 0}
    similar = client.get("/api/recommendations/similar/men-oxford-shirt-sky").json()
    assert similar[0]["product"]["category"]["slug"] == "men-shirts"
    assert len(client.get("/api/recommendations/outfits").json()) == 3
