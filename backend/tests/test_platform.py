"""Configuration, storage, rate limits, headers and migrations."""

import boto3
import pytest
from alembic import command
from moto import mock_aws
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.exceptions import NotFoundError
from app.core.rate_limit import get_limiter
from app.main import app
from app.services.storage import LocalStorage, S3Storage
from tests.conftest import alembic_config

PRODUCTION = {"environment": "production", "jwt_secret": "x" * 40, "cookie_secure": True, "email_backend": "smtp"}


def test_production_refuses_unsafe_settings():
    with pytest.raises(ValidationError, match="JWT_SECRET") as error:
        Settings(_env_file=None, environment="production")
    assert "COOKIE_SECURE" in str(error.value) and "EMAIL_BACKEND" in str(error.value)
    assert Settings(_env_file=None, **PRODUCTION).environment == "production"


@pytest.mark.parametrize("prefix", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_database_urls_from_hosting_providers_work(prefix):
    assert Settings(_env_file=None, database_url=f"{prefix}u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"


def test_secrets_are_not_printed():
    assert "x" * 40 not in repr(Settings(_env_file=None, **PRODUCTION))


def check_storage(storage) -> None:
    storage.put("private/a/b.jpg", b"data", "image/jpeg")
    assert storage.get("private/a/b.jpg") == b"data"
    storage.delete("private/a/b.jpg")
    storage.delete("private/a/b.jpg")
    with pytest.raises(NotFoundError):
        storage.get("private/a/b.jpg")


def test_local_storage(tmp_path):
    storage = LocalStorage(tmp_path / "files")
    check_storage(storage)
    (tmp_path / "secret.txt").write_text("secret")
    for key in ("../secret.txt", "/etc/passwd", "a/../../secret.txt", ""):
        with pytest.raises(NotFoundError):
            storage.get(key)


@mock_aws
def test_s3_storage():
    settings = Settings(_env_file=None, s3_bucket="photos", s3_access_key_id="test", s3_secret_access_key="test")
    boto3.client("s3", region_name="ap-south-1", aws_access_key_id="test", aws_secret_access_key="test").create_bucket(
        Bucket="photos", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"}
    )
    check_storage(S3Storage(settings))


def test_login_is_rate_limited_per_email(client, user, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    get_settings.cache_clear()
    get_limiter.cache_clear()
    codes = [
        client.post("/api/auth/login", json={"email": user.email, "password": "Wrong-pass-1"}).status_code
        for _ in range(11)
    ]
    assert codes == [401] * 10 + [429]
    blocked = client.post("/api/auth/login", json={"email": user.email, "password": "Wrong-pass-1"})
    assert int(blocked.headers["retry-after"]) > 0


def test_forwarded_header_is_ignored_unless_a_proxy_is_trusted(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")

    def attempt(address: str) -> int:
        return client.post(
            "/api/auth/forgot-password", json={"email": "a@example.com"}, headers={"X-Forwarded-For": address}
        ).status_code

    for hops, expected in (("0", 429), ("1", 202)):
        monkeypatch.setenv("TRUSTED_PROXY_HOPS", hops)
        get_settings.cache_clear()
        get_limiter.cache_clear()
        assert [attempt(f"10.0.0.{i}") for i in range(6)][-1] == expected


def test_security_headers_and_request_id(client):
    response = client.get("/health", headers={"X-Request-ID": "abc-12345678"})
    assert response.headers["x-request-id"] == "abc-12345678"
    assert response.headers["x-content-type-options"] == "nosniff" and response.headers["x-frame-options"] == "DENY"
    assert client.get("/health", headers={"X-Request-ID": "bad id\r"}).headers["x-request-id"] != "bad id"


def test_cors_allows_only_listed_origins(client):
    def preflight(origin: str):
        return client.options("/api/products", headers={"Origin": origin, "Access-Control-Request-Method": "GET"})

    assert preflight("http://localhost:5173").headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in preflight("https://evil.example").headers


def test_unexpected_errors_hide_details(monkeypatch):
    from fastapi.testclient import TestClient

    from app.services import catalogue

    monkeypatch.setattr(catalogue, "list_brands", lambda _: 1 / 0)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/api/brands")
    assert response.status_code == 500 and "division" not in response.text


def test_openapi_lists_the_required_endpoints(client):
    paths = client.get("/api/openapi.json").json()["paths"]
    for path in (
        "/api/auth/register",
        "/api/auth/refresh",
        "/api/users/me/preferences",
        "/api/products/{ref}",
        "/api/tryon/history",
        "/api/recommendations/similar/{product_ref}",
        "/api/cart/{item_id}",
        "/api/wishlist/{product_id}",
        "/api/orders/{order_id}",
        "/api/admin/dashboard",
    ):
        assert path in paths


def test_models_match_the_migrations():
    command.check(alembic_config())
