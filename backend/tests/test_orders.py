from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select

from app.models import Order
from tests.conftest import ADDRESS

COD = {"address": ADDRESS, "payment_method": "cash_on_delivery"}
CARD = {"address": ADDRESS, "payment_method": "mock_card", "mock_payment_token": "mock_approve"}


@pytest.fixture
def filled_cart(client, auth, shop):
    client.post("/api/cart", headers=auth, json={"product_size_id": shop.size_id(shop.tee, "M"), "quantity": 2})
    client.post("/api/cart", headers=auth, json={"product_size_id": shop.size_id(shop.denim, "32"), "quantity": 1})


def test_checkout_creates_an_order_and_empties_the_cart(client, auth, shop, filled_cart):
    order = client.post("/api/orders", headers=auth, json=CARD)
    assert order.status_code == 201, order.text
    body = order.json()
    assert body["number"] == "SF10001" or body["number"].startswith("SF")
    assert (body["subtotal"], body["shipping_fee"], body["total"], body["item_count"]) == (3197, 0, 3197, 3)
    assert body["payment_status"] == "paid" and body["is_mock_payment"] is True
    assert body["payment_reference"].startswith("MOCK-")
    assert client.get("/api/cart", headers=auth).json()["items"] == []
    assert shop.stock(shop.tee, "M") == 3 and shop.stock(shop.denim, "32") == 2


def test_order_keeps_the_price_paid(client, auth, db, shop, filled_cart):
    order = client.post("/api/orders", headers=auth, json=COD).json()
    shop.tee.price = 9999
    db.commit()
    again = client.get(f"/api/orders/{order['id']}", headers=auth).json()
    assert again["total"] == order["total"]


def test_declined_payment_changes_nothing(client, auth, db, shop, filled_cart):
    declined = client.post("/api/orders", headers=auth, json=CARD | {"mock_payment_token": "mock_decline"})
    assert declined.status_code == 402
    assert shop.stock(shop.tee, "M") == 5
    assert client.get("/api/cart", headers=auth).json()["item_count"] == 3
    assert db.scalar(select(func.count()).select_from(Order)) == 0


def test_checkout_rules(client, auth, shop):
    assert client.post("/api/orders", headers=auth, json=COD).json()["error"]["code"] == "cart_empty"
    assert client.post("/api/orders", headers=auth, json={"payment_method": "cash_on_delivery"}).status_code == 422
    assert client.post("/api/orders", json=COD).status_code == 401


def test_stock_is_checked_again_at_checkout(client, auth, db, shop, filled_cart):
    next(s for s in shop.tee.sizes if s.size == "M").stock = 1
    db.commit()
    response = client.post("/api/orders", headers=auth, json=COD)
    assert response.status_code == 409 and response.json()["error"]["code"] == "stock_changed"


def test_two_shoppers_cannot_buy_the_last_item(client, make_user, sign_in, db, shop):
    size = next(s for s in shop.polo.sizes if s.size == "L")
    size.stock = 1
    db.commit()
    shoppers = [sign_in(make_user()) for _ in range(4)]
    for headers in shoppers:
        assert client.post("/api/cart", headers=headers, json={"product_size_id": str(size.id)}).status_code == 201
    with ThreadPoolExecutor(4) as pool:
        codes = sorted(
            r.status_code for r in pool.map(lambda h: client.post("/api/orders", headers=h, json=COD), shoppers)
        )
    assert codes == [201, 409, 409, 409]
    assert shop.stock(shop.polo, "L") == 0


def test_double_click_places_one_order(client, auth, db, shop, filled_cart):
    with ThreadPoolExecutor(3) as pool:
        codes = sorted(
            r.status_code for r in pool.map(lambda _: client.post("/api/orders", headers=auth, json=COD), range(3))
        )
    assert codes == [201, 422, 422]
    assert db.scalar(select(func.count()).select_from(Order)) == 1


def test_saved_address_can_be_used_and_must_be_yours(client, auth, make_user, sign_in, shop, filled_cart):
    other = sign_in(make_user())
    foreign = client.post("/api/users/me/addresses", headers=other, json=ADDRESS).json()
    body = {"address_id": foreign["id"], "payment_method": "cash_on_delivery"}
    assert client.post("/api/orders", headers=auth, json=body).status_code == 404
    mine = client.post("/api/users/me/addresses", headers=auth, json=ADDRESS).json()
    assert client.post("/api/orders", headers=auth, json=body | {"address_id": mine["id"]}).status_code == 201


def test_address_can_be_saved_during_checkout(client, auth, shop, filled_cart):
    client.post("/api/orders", headers=auth, json=COD | {"save_address": True})
    assert len(client.get("/api/users/me/addresses", headers=auth).json()) == 1


def test_cancelling_restores_stock_and_refunds(client, auth, shop, filled_cart):
    order = client.post("/api/orders", headers=auth, json=CARD).json()
    cancelled = client.post(f"/api/orders/{order['id']}/cancel", headers=auth).json()
    assert (cancelled["status"], cancelled["payment_status"], cancelled["can_cancel"]) == (
        "cancelled",
        "refunded",
        False,
    )
    assert shop.stock(shop.tee, "M") == 5
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=auth).status_code == 409
    assert shop.stock(shop.tee, "M") == 5


def test_orders_are_private(client, auth, make_user, sign_in, shop, filled_cart):
    order = client.post("/api/orders", headers=auth, json=COD).json()
    other = sign_in(make_user())
    assert client.get(f"/api/orders/{order['id']}", headers=other).status_code == 404
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=other).status_code == 404
    assert client.get("/api/orders", headers=other).json()["total"] == 0
    assert client.get("/api/orders", headers=auth).json()["total"] == 1


def test_admin_moves_an_order_through_its_life(client, auth, admin_auth, shop, filled_cart):
    order = client.post("/api/orders", headers=auth, json=COD).json()
    url = f"/api/admin/orders/{order['id']}"
    assert client.patch(url, headers=admin_auth, json={"status": "delivered"}).status_code == 409
    for status in ("packed", "shipped", "delivered"):
        updated = client.patch(url, headers=admin_auth, json={"status": status})
        assert updated.json()["status"] == status
    assert updated.json()["payment_status"] == "paid", "cash is collected on delivery"
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=auth).status_code == 409


def test_reviews_need_a_delivered_order(client, auth, admin_auth, shop, filled_cart):
    url = f"/api/products/{shop.tee.slug}/reviews"
    review = {"rating": 4, "comment": "Soft and true to size."}
    assert client.put(url, headers=auth, json=review).status_code == 403
    order = client.post("/api/orders", headers=auth, json=COD).json()
    assert client.put(url, headers=auth, json=review).status_code == 403
    for status in ("packed", "shipped", "delivered"):
        client.patch(f"/api/admin/orders/{order['id']}", headers=admin_auth, json={"status": status})
    assert client.put(url, headers=auth, json=review).json()["rating"] == {"average": 4.0, "count": 1}
    edited = client.put(url, headers=auth, json=review | {"rating": 5}).json()
    assert edited["rating"] == {"average": 5.0, "count": 1} and edited["items"][0]["author"] == "Asha R."
    assert client.get(f"/api/products/{shop.tee.slug}").json()["rating"]["count"] == 1
    assert client.delete(url, headers=auth).json()["rating"] is None
