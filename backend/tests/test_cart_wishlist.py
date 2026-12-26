import uuid


def add(client, auth, size_id, quantity=1):
    return client.post("/api/cart", headers=auth, json={"product_size_id": size_id, "quantity": quantity})


def test_cart_totals_and_shipping(client, auth, shop):
    cart = add(client, auth, shop.size_id(shop.tee, "M"), 2).json()
    assert (cart["subtotal"], cart["shipping_fee"], cart["total"]) == (1198, 79, 1277)
    cart = add(client, auth, shop.size_id(shop.denim, "32")).json()
    assert (cart["subtotal"], cart["shipping_fee"], cart["item_count"]) == (3197, 0, 3)
    assert cart["can_checkout"] is True


def test_adding_the_same_size_merges_lines(client, auth, shop):
    size = shop.size_id(shop.tee, "M")
    add(client, auth, size, 2)
    cart = add(client, auth, size, 1).json()
    assert [(i["size"], i["quantity"]) for i in cart["items"]] == [("M", 3)]


def test_cart_respects_stock(client, auth, shop):
    assert add(client, auth, shop.size_id(shop.tee, "S")).json()["error"]["code"] == "out_of_stock"
    assert add(client, auth, shop.size_id(shop.tee, "M"), 6).json()["error"]["message"] == "Only 5 left in size M."
    assert add(client, auth, shop.size_id(shop.tee, "M"), 11).status_code == 422
    assert add(client, auth, str(uuid.uuid4())).status_code == 404


def test_update_quantity_and_size(client, auth, shop):
    item = add(client, auth, shop.size_id(shop.tee, "M")).json()["items"][0]
    url = f"/api/cart/{item['id']}"
    assert client.put(url, headers=auth, json={"quantity": 4}).json()["items"][0]["line_total"] == 2396
    assert client.put(url, headers=auth, json={"quantity": 0}).status_code == 422
    assert client.put(url, headers=auth, json={}).status_code == 422
    changed = client.put(url, headers=auth, json={"product_size_id": shop.size_id(shop.tee, "L")}).json()
    assert (changed["items"][0]["size"], changed["items"][0]["quantity"]) == ("L", 4)
    assert client.put(url, headers=auth, json={"product_size_id": shop.size_id(shop.denim, "32")}).status_code == 422


def test_changing_to_a_size_already_in_the_cart_merges(client, auth, shop):
    add(client, auth, shop.size_id(shop.tee, "M"), 2)
    items = add(client, auth, shop.size_id(shop.tee, "L"), 1).json()["items"]
    large = next(i for i in items if i["size"] == "L")
    merged = client.put(
        f"/api/cart/{large['id']}", headers=auth, json={"product_size_id": shop.size_id(shop.tee, "M")}
    ).json()
    assert [(i["size"], i["quantity"]) for i in merged["items"]] == [("M", 3)]


def test_cart_reports_problems_after_stock_changes(client, auth, db, shop):
    add(client, auth, shop.size_id(shop.polo, "L"), 2)
    next(s for s in shop.polo.sizes if s.size == "L").stock = 1
    db.commit()
    cart = client.get("/api/cart", headers=auth).json()
    assert cart["can_checkout"] is False
    assert "Only 1 left" in cart["items"][0]["problem"]


def test_cart_is_private(client, auth, make_user, sign_in, shop):
    item = add(client, auth, shop.size_id(shop.tee, "M")).json()["items"][0]
    other = sign_in(make_user())
    assert client.get("/api/cart", headers=other).json()["items"] == []
    assert client.put(f"/api/cart/{item['id']}", headers=other, json={"quantity": 2}).status_code == 404
    assert client.delete(f"/api/cart/{item['id']}", headers=other).status_code == 404
    assert client.get("/api/cart").status_code == 401


def test_cart_persists_across_sessions(client, user, sign_in, shop):
    add(client, sign_in(user), shop.size_id(shop.tee, "M"))
    assert client.get("/api/cart", headers=sign_in(user)).json()["item_count"] == 1


def test_wishlist_is_idempotent_and_ordered(client, auth, shop):
    for product in (shop.tee, shop.denim, shop.tee):
        assert client.post("/api/wishlist", headers=auth, json={"product_id": str(product.id)}).status_code == 201
    saved = client.get("/api/wishlist", headers=auth).json()
    assert [p["name"] for p in saved] == ["Straight Jeans", "Crew Tee"]
    left = client.delete(f"/api/wishlist/{shop.denim.id}", headers=auth).json()
    assert [p["name"] for p in left] == ["Crew Tee"]
    assert client.delete(f"/api/wishlist/{shop.denim.id}", headers=auth).status_code == 200


def test_wishlist_rejects_unknown_products_and_guests(client, auth, shop):
    assert client.post("/api/wishlist", headers=auth, json={"product_id": str(uuid.uuid4())}).status_code == 404
    assert client.get("/api/wishlist").status_code == 401
