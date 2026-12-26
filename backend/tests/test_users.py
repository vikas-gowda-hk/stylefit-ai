from sqlalchemy import func, select

from app.core.exceptions import NotFoundError
from app.models import Order, User
from app.services.storage import get_storage
from tests.conftest import ADDRESS, PASSWORD, picture


def test_profile_updates_only_the_fields_sent(client, auth):
    first = client.put(
        "/api/users/me", headers=auth, json={"height_cm": 172, "preferred_size": "M", "shopping_for": "men"}
    )
    assert first.json()["profile"]["height_cm"] == 172
    second = client.put("/api/users/me", headers=auth, json={"full_name": "Asha R", "height_cm": None})
    assert second.json()["full_name"] == "Asha R"
    assert second.json()["profile"]["height_cm"] is None
    assert second.json()["profile"]["preferred_size"] == "M"


def test_profile_rejects_impossible_values(client, auth):
    assert client.put("/api/users/me", headers=auth, json={"height_cm": 20}).status_code == 422
    assert client.put("/api/users/me", headers=auth, json={"role": "admin"}).status_code == 422


def test_changing_email_needs_the_password_and_restarts_verification(client, auth, outbox):
    refused = client.put("/api/users/me", headers=auth, json={"email": "new@example.com"})
    assert refused.json()["error"]["code"] == "wrong_password"
    changed = client.put("/api/users/me", headers=auth, json={"email": "new@example.com", "current_password": PASSWORD})
    assert changed.json()["email"] == "new@example.com"
    assert changed.json()["email_verified"] is False
    assert outbox[-1][0] == "new@example.com"


def test_preferences_round_trip(client, auth, shop):
    body = {"styles": ["Casual", "smart"], "colours": ["Navy"], "brands": ["nool"], "categories": ["men-t-shirts"]}
    saved = client.put("/api/users/me/preferences", headers=auth, json=body)
    assert saved.status_code == 200
    assert client.get("/api/users/me/preferences", headers=auth).json() == body | {"styles": ["casual", "smart"]}
    cleared = client.put("/api/users/me/preferences", headers=auth, json={"styles": ["casual"]})
    assert cleared.json()["brands"] == []


def test_preferences_reject_unknown_brand(client, auth, shop):
    assert client.put("/api/users/me/preferences", headers=auth, json={"brands": ["made-up"]}).status_code == 422


def test_profile_photo_is_private(client, auth, make_user, sign_in):
    uploaded = client.put(
        "/api/users/me/photo", headers=auth, files={"photo": ("me.jpg", picture(400, 400), "image/jpeg")}
    )
    assert uploaded.json()["profile"]["has_photo"] is True
    photo = client.get("/api/users/me/photo", headers=auth)
    assert photo.headers["content-type"] == "image/jpeg"
    assert "no-store" in photo.headers["cache-control"]
    assert client.get("/api/users/me/photo").status_code == 401
    assert client.get("/api/users/me/photo", headers=sign_in(make_user())).status_code == 404
    client.delete("/api/users/me/photo", headers=auth)
    assert client.get("/api/users/me/photo", headers=auth).status_code == 404


def test_addresses_belong_to_their_owner(client, auth, make_user, sign_in):
    first = client.post("/api/users/me/addresses", headers=auth, json=ADDRESS).json()
    assert first["is_default"] is True
    second = client.post("/api/users/me/addresses", headers=auth, json=ADDRESS | {"is_default": True}).json()
    addresses = client.get("/api/users/me/addresses", headers=auth).json()
    assert [a["id"] for a in addresses if a["is_default"]] == [second["id"]]
    other = sign_in(make_user())
    assert client.put(f"/api/users/me/addresses/{first['id']}", headers=other, json=ADDRESS).status_code == 404
    assert client.delete(f"/api/users/me/addresses/{first['id']}", headers=other).status_code == 404


def test_address_needs_an_indian_pincode(client, auth):
    assert client.post("/api/users/me/addresses", headers=auth, json=ADDRESS | {"pincode": "0123"}).status_code == 422


def test_deleting_the_account_removes_personal_data(client, db, auth, user, shop):
    client.put("/api/users/me/photo", headers=auth, files={"photo": ("me.jpg", picture(400, 400), "image/jpeg")})
    db.refresh(user.profile)
    key = user.profile.photo_key
    client.post("/api/cart", headers=auth, json={"product_size_id": shop.size_id(shop.tee, "M")})
    client.post("/api/orders", headers=auth, json={"address": ADDRESS, "payment_method": "cash_on_delivery"})
    assert client.request("DELETE", "/api/users/me", headers=auth, json={"password": "Wrong-1234"}).status_code == 400
    assert client.request("DELETE", "/api/users/me", headers=auth, json={"password": PASSWORD}).status_code == 204
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(User)) == 0
    assert db.scalar(select(Order)).user_id is None
    try:
        get_storage().get(key)
        raise AssertionError("photo still stored")
    except NotFoundError:
        pass


def test_dashboard_counts(client, auth, shop):
    client.post("/api/wishlist", headers=auth, json={"product_id": str(shop.tee.id)})
    client.get(f"/api/products/{shop.polo.slug}", headers=auth)
    body = client.get("/api/users/me/dashboard", headers=auth).json()
    assert body["wishlist_count"] == 1 and body["order_count"] == 0
    assert {a["text"] for a in body["activity"]} == {"Saved Crew Tee", "Viewed Pique Polo"}
