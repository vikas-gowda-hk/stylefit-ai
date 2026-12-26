import pytest

from tests.conftest import picture


def names(response) -> list[str]:
    assert response.status_code == 200, response.text
    return [f"{p['name']} {p['colour']['name']}" for p in response.json()["items"]]


def test_catalogue_is_public_and_paginated(client, shop):
    first = client.get("/api/products", params={"page_size": 2, "sort": "price_asc"}).json()
    assert (first["total"], first["pages"], len(first["items"])) == (5, 3, 2)
    seen = [
        p["id"]
        for n in (1, 2, 3)
        for p in client.get("/api/products", params={"page_size": 2, "page": n}).json()["items"]
    ]
    assert len(set(seen)) == 5


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"q": "navy tee"}, {"Crew Tee Navy"}),
        ({"q": "tees"}, {"Crew Tee Navy", "Crew Tee White"}),
        ({"q": "nool jeans"}, {"Straight Jeans Indigo"}),
        (
            {"q": "100%"},
            {"Crew Tee Navy", "Crew Tee White", "Pique Polo Forest", "Straight Jeans Indigo", "Day Dress Marigold"},
        ),
        ({"q": "'; DROP TABLE products; --"}, set()),
        ({"category": "men"}, {"Crew Tee Navy", "Crew Tee White", "Pique Polo Forest", "Straight Jeans Indigo"}),
        ({"category": "women-dresses"}, {"Day Dress Marigold"}),
        ({"brand": "sanje"}, {"Pique Polo Forest", "Day Dress Marigold"}),
        ({"brand": "sanje", "category": "men"}, {"Pique Polo Forest"}),
        ({"colour": ["Navy", "White"]}, {"Crew Tee Navy", "Crew Tee White"}),
        ({"size": "S"}, {"Day Dress Marigold"}),
        ({"min_price": 1000, "max_price": 1900}, {"Pique Polo Forest", "Day Dress Marigold"}),
        ({"style": "party"}, {"Day Dress Marigold"}),
        ({"category": "does-not-exist"}, set()),
    ],
)
def test_search_and_filters(client, shop, params, expected):
    assert set(names(client.get("/api/products", params=params))) == expected


def test_sorting(client, shop):
    prices = [p["price"] for p in client.get("/api/products", params={"sort": "price_desc"}).json()["items"]]
    assert prices == sorted(prices, reverse=True)
    assert client.get("/api/products", params={"sort": "random"}).status_code == 422


def test_facets_follow_the_category(client, shop):
    facets = client.get("/api/products/facets", params={"category": "men-t-shirts"}).json()
    assert {b["value"]: b["count"] for b in facets["brands"]} == {"nool": 2, "sanje": 1}
    assert [s["value"] for s in facets["sizes"]] == ["M", "L"]
    assert (facets["min_price"], facets["max_price"]) == (599, 1099)


def test_product_detail_by_slug_or_id_with_variants(client, shop):
    by_slug = client.get(f"/api/products/{shop.tee.slug}").json()
    by_id = client.get(f"/api/products/{shop.tee.id}").json()
    assert by_slug == by_id
    assert {v["colour"]["name"] for v in by_slug["variants"]} == {"Navy", "White"}
    assert by_slug["rating"] is None
    assert client.get("/api/products/not-a-product").status_code == 404


def test_media_serves_product_images_only(client, shop):
    url = client.get(f"/api/products/{shop.tee.slug}").json()["images"][0]["url"]
    assert client.get(url).headers["content-type"] == "image/webp"
    for path in (
        "/api/media/../private/x",
        "/api/media/%2e%2e/private/x",
        "/api/media/..%2Fprivate%2Fx",
        "/api/media/",
    ):
        assert client.get(path).status_code == 404


# ---------------------------------------------------------------- admin writes


def body(shop, **changes) -> dict:
    return {
        "name": "Linen Shirt",
        "brand_id": str(shop.nool.id),
        "category_id": str(shop.tees.id),
        "price": 1299,
        "colour_name": "Sky",
        "colour_hex": "#A9C4E2",
        "material": "100% linen",
        "description": "A breathable linen shirt for summer.",
        "garment_area": "upper_body",
        "sizes": [{"size": "M", "stock": 4}, {"size": "L", "stock": 0}],
    } | changes


def test_admin_product_life_cycle(client, admin_auth, shop):
    created = client.post("/api/products", headers=admin_auth, json=body(shop))
    assert created.status_code == 201, created.text
    product = created.json()
    assert product["slug"] == "men-linen-shirt-sky"
    kept = product["sizes"][0]["id"]
    changed = client.put(
        f"/api/products/{product['id']}",
        headers=admin_auth,
        json=body(shop, price=999, is_active=False, sizes=[{"size": "XL", "stock": 1}, {"size": "M", "stock": 7}]),
    ).json()
    assert changed["price"] == 999
    assert [(s["size"], s["stock"]) for s in changed["sizes"]] == [("XL", 1), ("M", 7)]
    assert changed["sizes"][1]["id"] == kept, "a kept size keeps its id, so carts stay valid"
    assert client.get(f"/api/products/{product['id']}").status_code == 404, "hidden products are not public"
    assert client.get("/api/admin/products", headers=admin_auth, params={"q": "linen"}).json()["total"] == 1
    assert client.delete(f"/api/products/{product['id']}", headers=admin_auth).status_code == 204


def test_product_validation(client, admin_auth, shop):
    for bad in (
        {"price": 0},
        {"sizes": []},
        {"colour_hex": "blue"},
        {"sizes": [{"size": "M", "stock": 1}, {"size": "m", "stock": 1}]},
    ):
        assert client.post("/api/products", headers=admin_auth, json=body(shop, **bad)).status_code == 422
    top_level = body(shop, category_id=str(shop.tees.parent_id))
    assert client.post("/api/products", headers=admin_auth, json=top_level).status_code == 422


def test_product_images(client, admin_auth, shop):
    url = f"/api/products/{shop.tee.id}/images"
    added = client.post(
        url,
        headers=admin_auth,
        files={"image": ("a.png", picture(900, 900, "PNG"), "image/png")},
        data={"alt": "Side view"},
    )
    assert added.status_code == 201
    image = added.json()["images"][-1]
    assert image["alt"] == "Side view" and client.get(image["url"]).status_code == 200
    removed = client.delete(f"{url}/{image['id']}", headers=admin_auth)
    assert len(removed.json()["images"]) == 1
    assert client.get(image["url"]).status_code == 404
    assert (
        client.post(url, headers=admin_auth, files={"image": ("a.png", b"not an image", "image/png")}).status_code
        == 422
    )


def test_stock_update(client, admin_auth, shop):
    client.patch(f"/api/products/{shop.tee.id}/stock", headers=admin_auth, json={"sizes": [{"size": "S", "stock": 12}]})
    assert shop.stock(shop.tee, "S") == 12
    unknown = client.patch(
        f"/api/products/{shop.tee.id}/stock", headers=admin_auth, json={"sizes": [{"size": "XXL", "stock": 1}]}
    )
    assert unknown.status_code == 422


def test_brand_and_category_management(client, admin_auth, shop):
    brand = client.post("/api/brands", headers=admin_auth, json={"name": "Tarka", "slug": "tarka"}).json()
    assert client.post("/api/brands", headers=admin_auth, json={"name": "Tarka", "slug": "tarka-2"}).status_code == 409
    assert (
        client.put(f"/api/brands/{brand['id']}", headers=admin_auth, json={"name": "Tarka St", "slug": "tarka"}).json()[
            "name"
        ]
        == "Tarka St"
    )
    assert client.delete(f"/api/brands/{brand['id']}", headers=admin_auth).status_code == 204
    assert client.delete(f"/api/brands/{shop.nool.id}", headers=admin_auth).status_code == 409, (
        "brand still has products"
    )
    tree = client.post("/api/categories", headers=admin_auth, json={"name": "Kids", "slug": "kids"}).json()
    assert "kids" in [c["slug"] for c in tree]
    nested = {"name": "Deep", "slug": "deep", "parent_id": str(shop.tees.id)}
    assert client.post("/api/categories", headers=admin_auth, json=nested).status_code == 422
    assert client.delete(f"/api/categories/{shop.tees.id}", headers=admin_auth).status_code == 409


def test_category_tree_counts_products(client, shop):
    men = next(c for c in client.get("/api/categories").json() if c["slug"] == "men")
    assert men["product_count"] == 4
    assert {c["slug"]: c["product_count"] for c in men["children"]} == {"men-t-shirts": 3, "men-jeans": 1}
