"""The try-on workflow, with a fake provider standing in for the GPU."""

import uuid
from datetime import timedelta

import pytest
from sqlalchemy import select, update

from app.ai import registry
from app.ai.base import NOT_CONFIGURED_MESSAGE, ProviderError, TryOnOutput, TryOnRequest, VirtualTryOnProvider
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.security import utcnow
from app.models import TryOnSession, TryOnStatus, TryOnUsage
from app.services import tryon
from app.services.storage import get_storage
from tests.conftest import PASSWORD, picture


class FakeProvider(VirtualTryOnProvider):
    name, model_name, license_note = "fake", "test-double", "tests only"

    def __init__(self) -> None:
        self.requests: list[TryOnRequest] = []
        self.error: Exception | None = None
        self.output = picture(600, 800, brightness=90)

    def generate(self, request: TryOnRequest) -> TryOnOutput:
        self.requests.append(request)
        if self.error:
            raise self.error
        return TryOnOutput(self.output, self.model_name)


@pytest.fixture
def provider(monkeypatch) -> FakeProvider:
    fake = FakeProvider()
    state = registry.ProviderState(fake)
    monkeypatch.setattr(tryon, "get_provider_state", lambda: state)
    return fake


@pytest.fixture
def start(client, auth, shop):
    def _start(photo: bytes | None = None, headers=None, **fields):
        data = {"product_id": shop.tee.slug, "garment_area": "upper_body", "consent": "true"} | fields
        return client.post(
            "/api/tryon",
            headers=headers or auth,
            data=data,
            files={"photo": ("me.jpg", photo or picture(), "image/jpeg")},
        )

    return _start


def test_unconfigured_provider_is_reported_and_nothing_is_stored(client, db, start):
    status = client.get("/api/tryon/status").json()
    assert status["configured"] is False and status["message"] == NOT_CONFIGURED_MESSAGE
    response = start()
    assert response.status_code == 503
    assert response.json()["error"] == {"code": "tryon_not_configured", "message": NOT_CONFIGURED_MESSAGE}
    assert db.scalar(select(TryOnSession)) is None
    assert client.get("/health").json()["status"] == "ok", "a missing AI provider never makes the app unhealthy"


def test_successful_tryon(client, auth, provider, start):
    created = start()
    assert created.status_code == 202, created.text
    session = client.get(f"/api/tryon/{created.json()['id']}", headers=auth).json()
    assert (session["status"], session["has_result"], session["model_name"]) == ("completed", True, "test-double")
    assert (session["result_width"], session["result_height"]) == (600, 800)
    assert session["product"]["slug"] == "crew-tee-navy"
    result = client.get(f"/api/tryon/{session['id']}/result", headers=auth)
    assert result.headers["content-type"] == "image/jpeg" and result.headers["cache-control"] == "private, no-store"
    request = provider.requests[0]
    assert request.area == "upper_body" and "Crew Tee" in request.garment_description
    assert request.person_image[:2] == request.garment_image[:2] == b"\xff\xd8"


def test_consent_is_required(start, provider):
    response = start(consent="false")
    assert response.status_code == 422 and response.json()["error"]["code"] == "consent_required"
    assert provider.requests == []


def test_provider_failure_reaches_the_user_in_plain_words(client, auth, provider, start):
    provider.error = ProviderError(
        "timeout", "The try-on took too long and was stopped. Try again.", "secret internal detail"
    )
    session = client.get(f"/api/tryon/{start().json()['id']}", headers=auth).json()
    assert session["status"] == "failed" and session["has_result"] is False
    assert session["error_message"] == "The try-on took too long and was stopped. Try again."
    assert "secret" not in str(session)


@pytest.mark.parametrize("failure", ["crash", "garbage"])
def test_unexpected_failures_are_contained(client, auth, provider, start, failure):
    if failure == "crash":
        provider.error = RuntimeError("boom")
    else:
        provider.output = b"this is not an image"
    session = client.get(f"/api/tryon/{start().json()['id']}", headers=auth).json()
    assert session["status"] == "failed" and session["error_message"]


def test_results_are_private(client, auth, provider, start, make_user, sign_in):
    session_id = start().json()["id"]
    other = sign_in(make_user())
    for path in ("", "/photo", "/result"):
        assert client.get(f"/api/tryon/{session_id}{path}", headers=other).status_code == 404
        assert client.get(f"/api/tryon/{session_id}{path}").status_code == 401
    assert client.delete(f"/api/tryon/{session_id}", headers=other).status_code == 404
    assert client.get("/api/tryon/history", headers=other).json()["total"] == 0


def test_save_history_and_delete(client, db, auth, provider, start):
    first, second = start().json()["id"], start().json()["id"]
    saved = client.patch(f"/api/tryon/{first}", headers=auth, json={"saved": True}).json()
    assert (
        saved["is_saved"] is True
        and saved["expires_at"] > client.get(f"/api/tryon/{second}", headers=auth).json()["expires_at"]
    )
    assert client.get("/api/tryon/history", headers=auth, params={"saved": True}).json()["total"] == 1
    row = db.get(TryOnSession, uuid.UUID(first))
    keys = (row.photo_key, row.result.image_key)
    assert client.delete(f"/api/tryon/{first}", headers=auth).status_code == 204
    for key in keys:
        with pytest.raises(NotFoundError):
            get_storage().get(key)
    assert client.delete("/api/tryon/history", headers=auth).json()["message"] == "Deleted 1 try-on."
    usage = db.scalars(select(TryOnUsage)).all()
    assert [u.status for u in usage] == ["completed", "completed"], "anonymous counts remain"


def test_one_tryon_at_a_time(client, db, auth, provider, start):
    session_id = start().json()["id"]
    db.execute(update(TryOnSession).values(status=TryOnStatus.PROCESSING))
    db.commit()
    assert start().json()["error"]["code"] == "tryon_in_progress"
    db.execute(update(TryOnSession).values(updated_at=utcnow() - timedelta(hours=1)))
    db.commit()
    assert client.get(f"/api/tryon/{session_id}", headers=auth).json()["status"] == "failed", "stale work is closed"
    assert start().status_code == 202


def test_daily_limit(client, provider, start, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("TRYON_DAILY_LIMIT", "2")
    get_settings.cache_clear()
    assert [start().status_code for _ in range(3)] == [202, 202, 429]


def test_expired_sessions_are_purged(client, db, auth, provider, start):
    start()
    row = db.scalar(select(TryOnSession))
    photo_key = row.photo_key
    assert tryon.purge_expired(db) == 0
    row.expires_at = utcnow() - timedelta(minutes=1)
    db.commit()
    assert tryon.purge_expired(db) == 1
    with pytest.raises(NotFoundError):
        get_storage().get(photo_key)


def test_deleting_the_account_deletes_tryon_photos(client, db, auth, provider, start):
    start()
    row = db.scalar(select(TryOnSession))
    keys = (row.photo_key, row.result.image_key)
    assert client.request("DELETE", "/api/users/me", headers=auth, json={"password": PASSWORD}).status_code == 204
    for key in keys:
        with pytest.raises(NotFoundError):
            get_storage().get(key)


def test_result_is_discarded_if_the_session_was_deleted_meanwhile(client, db, user, auth, provider, shop, monkeypatch):
    session = tryon.create_session(db, user, shop.tee.slug, "upper_body", picture(), True)

    def delete_then_answer(request):
        client.delete(f"/api/tryon/{session.id}", headers=auth)
        return TryOnOutput(provider.output, "late")

    monkeypatch.setattr(provider, "generate", delete_then_answer)
    tryon.run_session(session.id)
    db.expire_all()
    assert db.scalar(select(TryOnSession)) is None
