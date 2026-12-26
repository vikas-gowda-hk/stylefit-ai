import re
from datetime import timedelta

import jwt
import pytest
from sqlalchemy import select, update

from app.core.config import get_settings
from app.core.security import utcnow
from app.models import RefreshToken, User
from tests.conftest import PASSWORD

NEW_USER = {
    "full_name": "Ravi Kumar",
    "email": "Ravi@Example.com",
    "phone": "98450 12345",
    "password": "Monsoon-42",
    "confirm_password": "Monsoon-42",
}


def link_token(message: tuple[str, str, str]) -> str:
    return re.search(r"token=(\S+)", message[2]).group(1)


def test_register_creates_account_and_session(client, db, outbox):
    response = client.post("/api/auth/register", json=NEW_USER)
    assert response.status_code == 201
    session = response.json()["session"]
    assert session["user"]["email"] == "ravi@example.com"
    assert session["user"]["role"] == "customer"
    assert "password" not in response.text
    stored = db.scalar(select(User))
    assert stored.password_hash.startswith("$argon2id$")
    assert outbox[0][0] == "ravi@example.com"
    me = client.get("/api/users/me", headers={"Authorization": f"Bearer {session['access_token']}"})
    assert me.json()["full_name"] == "Ravi Kumar"


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"email": "not-an-email"}, "email"),
        ({"password": "short1", "confirm_password": "short1"}, "password"),
        ({"password": "allletters", "confirm_password": "allletters"}, "password"),
        ({"full_name": " "}, "full_name"),
        ({"phone": "12"}, "phone"),
        ({"confirm_password": "Different-1"}, "request"),
        ({"role": "admin"}, "role"),
    ],
)
def test_register_rejects_bad_input(client, change, field):
    response = client.post("/api/auth/register", json=NEW_USER | change)
    assert response.status_code == 422
    assert field in response.json()["error"]["fields"]


def test_register_rejects_duplicate_email_in_any_case(client, user):
    response = client.post("/api/auth/register", json=NEW_USER | {"email": "ASHA@example.com"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_taken"


def test_login_gives_the_same_error_for_unknown_email_and_wrong_password(client, user):
    unknown = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
    wrong = client.post("/api/auth/login", json={"email": user.email, "password": "Wrong-pass-1"})
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_deactivated_account_cannot_sign_in(client, make_user):
    user = make_user(is_active=False)
    response = client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 403


def test_refresh_token_is_an_http_only_cookie(client, user):
    response = client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD})
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/api/auth" in cookie
    assert "refresh" not in response.text


def test_refresh_rotates_the_token(client, auth):
    before = client.cookies["stylefit_refresh"]
    response = client.post("/api/auth/refresh")
    assert response.status_code == 200
    assert client.cookies["stylefit_refresh"] != before


def test_replaying_an_old_refresh_token_ends_the_session(client, db, auth):
    stolen = client.cookies["stylefit_refresh"]
    client.post("/api/auth/refresh")
    current = client.cookies["stylefit_refresh"]
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.revoked_at.is_not(None))
        .values(revoked_at=utcnow() - timedelta(minutes=5))
    )
    db.commit()
    client.cookies.set("stylefit_refresh", stolen, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401
    client.cookies.clear()
    client.cookies.set("stylefit_refresh", current, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401


def test_two_tabs_can_refresh_together(client, auth):
    token = client.cookies["stylefit_refresh"]
    assert client.post("/api/auth/refresh").status_code == 200
    client.cookies.clear()
    client.cookies.set("stylefit_refresh", token, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 200


def test_logout_revokes_the_refresh_token(client, auth):
    token = client.cookies["stylefit_refresh"]
    assert client.post("/api/auth/logout").status_code == 200
    client.cookies.clear()
    client.cookies.set("stylefit_refresh", token, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401


def test_password_reset_flow(client, user, outbox, auth):
    assert client.post("/api/auth/forgot-password", json={"email": user.email}).status_code == 202
    token = link_token(outbox[-1])
    changed = client.post("/api/auth/reset-password", json={"token": token, "password": "Brand-new-7"})
    assert changed.status_code == 200
    assert client.post("/api/auth/login", json={"email": user.email, "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={"email": user.email, "password": "Brand-new-7"}).status_code == 200
    reused = client.post("/api/auth/reset-password", json={"token": token, "password": "Another-8x"})
    assert reused.json()["error"]["code"] == "invalid_token"


def test_forgot_password_does_not_reveal_accounts(client, user, outbox):
    known = client.post("/api/auth/forgot-password", json={"email": user.email})
    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.json() == unknown.json() and known.status_code == unknown.status_code
    assert len(outbox) == 1


def test_email_verification_flow(client, outbox):
    session = client.post("/api/auth/register", json=NEW_USER).json()["session"]
    assert session["user"]["email_verified"] is False
    assert client.post("/api/auth/verify-email", json={"token": link_token(outbox[0])}).status_code == 200
    me = client.get("/api/users/me", headers={"Authorization": f"Bearer {session['access_token']}"})
    assert me.json()["email_verified"] is True


def test_verification_can_be_required_before_sign_in(client, monkeypatch, outbox):
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION", "true")
    get_settings.cache_clear()
    assert client.post("/api/auth/register", json=NEW_USER).json()["session"] is None
    credentials = {"email": NEW_USER["email"], "password": NEW_USER["password"]}
    assert client.post("/api/auth/login", json=credentials).json()["error"]["code"] == "email_not_verified"
    client.post("/api/auth/verify-email", json={"token": link_token(outbox[0])})
    assert client.post("/api/auth/login", json=credentials).status_code == 200


@pytest.mark.parametrize("header", [None, "Bearer nonsense", "Basic abc"])
def test_protected_route_needs_a_valid_token(client, header):
    response = client.get("/api/users/me", headers={"Authorization": header} if header else {})
    assert response.status_code == 401


def test_expired_and_forged_tokens_are_rejected(client, user):
    payload = {"sub": str(user.id), "type": "access", "exp": utcnow() - timedelta(seconds=1)}
    secret = get_settings().jwt_secret.get_secret_value()
    expired = jwt.encode(payload, secret, "HS256")
    forged = jwt.encode(payload | {"exp": utcnow() + timedelta(hours=1)}, "another-secret-another-secret-1234", "HS256")
    assert (
        client.get("/api/users/me", headers={"Authorization": f"Bearer {expired}"}).json()["error"]["code"]
        == "token_expired"
    )
    assert client.get("/api/users/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_change_password_checks_the_current_one(client, auth):
    wrong = client.post(
        "/api/auth/change-password", headers=auth, json={"current_password": "Nope-1234", "new_password": "Fresh-1234"}
    )
    assert wrong.json()["error"]["code"] == "wrong_password"
    right = client.post(
        "/api/auth/change-password", headers=auth, json={"current_password": PASSWORD, "new_password": "Fresh-1234"}
    )
    assert right.status_code == 200
