import uuid

import pytest

from app.models import TryOnUsage
from tests.conftest import ADDRESS

ADMIN_ROUTES = [
    ("GET", "/api/admin/dashboard"),
    ("GET", "/api/admin/users"),
    ("GET", "/api/admin/orders"),
    ("GET", "/api/admin/products"),
    ("GET", "/api/admin/tryon-stats"),
    ("POST", "/api/products"),
    ("POST", "/api/brands"),
    ("POST", "/api/categories"),
    ("PATCH", "/api/admin/users/00000000-0000-0000-0000-000000000000"),
    ("DELETE", "/api/products/00000000-0000-0000-0000-000000000000"),
]


@pytest.mark.parametrize(("method", "path"), ADMIN_ROUTES)
def test_admin_routes_refuse_guests_and_customers(client, auth, method, path):
    assert client.request(method, path).status_code == 401
    assert client.request(method, path, headers=auth).status_code == 403


def test_dashboard_numbers(client, auth, admin_auth, shop):
    client.post("/api/cart", headers=auth, json={"product_size_id": shop.size_id(shop.denim, "32")})
    client.post("/api/orders", headers=auth, json={"address": ADDRESS, "payment_method": "mock_card"})
    body = client.get("/api/admin/dashboard", headers=admin_auth).json()
    assert (body["revenue"], body["orders_total"], body["orders_open"], body["customers"]) == (1999, 1, 1, 1)
    assert len(body["daily"]) == 14 and body["daily"][-1]["orders"] == 1
    assert body["low_stock"][0]["stock"] == 0
    assert body["recent_orders"][0]["customer_email"] == "asha@example.com"
    assert body["tryon"]["configured"] is False


def test_admin_searches_orders(client, auth, admin_auth, shop):
    client.post("/api/cart", headers=auth, json={"product_size_id": shop.size_id(shop.denim, "32")})
    number = client.post("/api/orders", headers=auth, json={"address": ADDRESS, "payment_method": "mock_card"}).json()[
        "number"
    ]
    for params, total in (
        ({"q": number}, 1),
        ({"q": "asha@"}, 1),
        ({"q": "nobody"}, 0),
        ({"status": "placed"}, 1),
        ({"status": "shipped"}, 0),
    ):
        assert client.get("/api/admin/orders", headers=admin_auth, params=params).json()["total"] == total


def test_admin_can_deactivate_a_customer_at_once(client, auth, user, admin_auth):
    listed = client.get("/api/admin/users", headers=admin_auth, params={"q": "asha"}).json()
    assert listed["total"] == 1 and "password" not in str(listed)
    assert client.get("/api/users/me", headers=auth).status_code == 200
    updated = client.patch(f"/api/admin/users/{user.id}", headers=admin_auth, json={"is_active": False})
    assert updated.json()["is_active"] is False
    assert client.get("/api/users/me", headers=auth).status_code == 401


def test_tryon_figures_survive_photo_deletion(client, admin_auth, db, shop):
    db.add_all(
        [
            TryOnUsage(id=uuid.uuid4(), product_id=shop.tee.id, provider="fake", status="completed", duration_ms=8000),
            TryOnUsage(id=uuid.uuid4(), product_id=shop.tee.id, provider="fake", status="failed", duration_ms=500),
        ]
    )
    db.commit()
    stats = client.get("/api/admin/tryon-stats", headers=admin_auth).json()
    assert (stats["total"], stats["completed"], stats["failed"], stats["average_seconds"]) == (2, 1, 1, 8.0)
    assert stats["top_products"] == [{"name": "Crew Tee", "count": 2}]
    assert client.get("/api/admin/dashboard", headers=admin_auth).json()["daily"][-1]["tryons"] == 2


def test_admin_cannot_lock_themselves_out(client, admin_auth):
    me = client.get("/api/users/me", headers=admin_auth).json()["id"]
    assert client.patch(f"/api/admin/users/{me}", headers=admin_auth, json={"role": "customer"}).status_code == 409


def test_promoted_customer_gains_access(client, auth, user, admin_auth):
    client.patch(f"/api/admin/users/{user.id}", headers=admin_auth, json={"role": "admin"})
    assert client.get("/api/admin/dashboard", headers=auth).status_code == 200
