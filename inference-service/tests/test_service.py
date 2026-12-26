"""HTTP contract tests. A stub replaces the model, so no GPU or weights are needed."""

import io
from types import SimpleNamespace

import pytest
import service
from fastapi.testclient import TestClient
from PIL import Image

AUTH = {"Authorization": "Bearer secret"}


def jpeg(size=(300, 400)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "grey").save(buffer, "JPEG")
    return buffer.getvalue()


@pytest.fixture
def calls(monkeypatch) -> list[dict]:
    recorded: list[dict] = []

    def pipeline(**kwargs):
        recorded.append(kwargs)
        return SimpleNamespace(images=[Image.new("RGB", (576, 864), "teal")])

    monkeypatch.setenv("INFERENCE_SERVICE_TOKEN", "secret")
    monkeypatch.setattr(service, "load_pipeline", lambda: pipeline)
    return recorded


@pytest.fixture
def client(calls):
    with TestClient(service.app) as test_client:
        yield test_client


def files(**overrides):
    return {"person": ("person.jpg", jpeg(), "image/jpeg"), "garment": ("garment.jpg", jpeg(), "image/jpeg")} | overrides


def test_generates_an_image(client, calls):
    response = client.post("/v1/try-on", headers=AUTH, data={"area": "full_body"}, files=files())
    assert response.status_code == 200 and response.headers["x-model-name"] == "fashn-vton-1.5"
    assert Image.open(io.BytesIO(response.content)).size == (576, 864)
    assert calls[0]["category"] == "one-pieces" and calls[0]["garment_photo_type"] == "flat-lay"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}])
def test_requires_the_token(client, headers):
    assert client.post("/v1/try-on", headers=headers, data={"area": "upper_body"}, files=files()).status_code == 401


def test_rejects_bad_input(client):
    assert client.post("/v1/try-on", headers=AUTH, data={"area": "hat"}, files=files()).status_code == 422
    broken = files(person=("person.jpg", b"nope", "image/jpeg"))
    assert client.post("/v1/try-on", headers=AUTH, data={"area": "upper_body"}, files=broken).status_code == 422


def test_will_not_start_without_a_token(calls, monkeypatch):
    monkeypatch.delenv("INFERENCE_SERVICE_TOKEN")
    with pytest.raises(RuntimeError), TestClient(service.app):
        pass
