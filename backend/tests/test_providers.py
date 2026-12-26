"""Each provider against a scripted HTTP transport. No network, no credits."""

import base64
import json

import httpx
import pytest

from app.ai.base import ProviderError, ProviderNotConfiguredError, TryOnRequest
from app.ai.providers.fashn import FashnProvider
from app.ai.providers.replicate_idm_vton import ReplicateIdmVtonProvider
from app.ai.providers.self_hosted import SelfHostedProvider
from app.ai.registry import get_provider_state
from app.core.config import Settings, get_settings
from app.models import GarmentArea
from tests.conftest import picture

RESULT = picture(600, 800)
REQUEST = TryOnRequest(picture(), picture(600, 800), GarmentArea.FULL_BODY, "Teal dress")


def settings(**values) -> Settings:
    defaults = {
        "tryon_timeout_seconds": 10,
        "tryon_poll_seconds": 0.01,
        "fashn_api_key": "fa-key",
        "replicate_api_token": "r8-key",
        "accept_noncommercial_license": True,
        "inference_service_url": "https://gpu.example.com",
        "inference_service_token": "gpu-key",
    }
    return Settings(_env_file=None, **(defaults | values))


def scripted(*responses: httpx.Response | Exception):
    """A transport that answers in order and records what it was sent."""
    seen: list[httpx.Request] = []
    queue = list(responses)

    def handle(request: httpx.Request) -> httpx.Response:
        request.read()
        seen.append(request)
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, Exception):
            raise answer
        return answer

    return httpx.MockTransport(handle), seen


def ok(**body) -> httpx.Response:
    return httpx.Response(200, json=body)


# ---------------------------------------------------------------- FASHN


def test_fashn_submits_then_polls():
    inline = "data:image/jpeg;base64," + base64.b64encode(RESULT).decode()
    transport, seen = scripted(
        ok(id="job1", error=None),
        ok(id="job1", status="processing"),
        ok(id="job1", status="completed", output=[inline]),
    )
    output = FashnProvider(settings(), transport).generate(REQUEST)
    assert output.image == RESULT and output.model_name == "tryon-v1.6"
    assert (
        str(seen[0].url) == "https://api.fashn.ai/v1/run" and str(seen[1].url) == "https://api.fashn.ai/v1/status/job1"
    )
    assert seen[0].headers["authorization"] == "Bearer fa-key"
    sent = json.loads(seen[0].content)
    assert sent["model_name"] == "tryon-v1.6"
    assert sent["inputs"]["category"] == "one-pieces" and sent["inputs"]["return_base64"] is True
    assert sent["inputs"]["model_image"].startswith("data:image/jpeg;base64,")


def test_fashn_explains_a_missing_pose():
    transport, _ = scripted(ok(id="j"), ok(id="j", status="failed", error={"name": "PoseError", "message": "no pose"}))
    with pytest.raises(ProviderError) as error:
        FashnProvider(settings(), transport).generate(REQUEST)
    assert error.value.code == "fashn_PoseError" and "body pose" in error.value.public_message


def test_polling_gives_up_after_the_timeout():
    transport, _ = scripted(ok(id="j"), ok(id="j", status="in_queue"))
    provider = FashnProvider(settings(), transport)
    provider._settings = settings().model_copy(update={"tryon_timeout_seconds": 0.05})
    with pytest.raises(ProviderError) as error:
        provider.generate(REQUEST)
    assert error.value.code == "timeout"


# ---------------------------------------------------------------- IDM-VTON on Replicate


def test_replicate_sends_the_documented_input_and_downloads_with_the_token():
    transport, seen = scripted(
        httpx.Response(201, json={"id": "p1", "status": "starting"}),
        ok(id="p1", status="succeeded", output="https://replicate.delivery/out.jpg"),
        httpx.Response(200, content=RESULT),
    )
    output = ReplicateIdmVtonProvider(settings(), transport).generate(REQUEST)
    assert output.image == RESULT and output.model_name == "IDM-VTON"
    sent = json.loads(seen[0].content)
    assert set(sent["input"]) == {"human_img", "garm_img", "garment_des", "category", "crop"}
    assert sent["input"]["category"] == "dresses" and len(sent["version"]) == 64
    assert len(sent["input"]["human_img"]) <= 256 * 1024
    assert seen[2].headers["authorization"] == "Bearer r8-key"


def test_replicate_token_is_not_sent_to_other_hosts():
    transport, seen = scripted(
        ok(id="p1", status="succeeded", output=["https://replicate.delivery.evil.example/out.jpg"]),
        httpx.Response(200, content=RESULT),
    )
    ReplicateIdmVtonProvider(settings(), transport).generate(REQUEST)
    assert "authorization" not in seen[1].headers


def test_plain_http_results_are_refused():
    transport, _ = scripted(ok(id="p1", status="succeeded", output="http://replicate.delivery/out.jpg"))
    with pytest.raises(ProviderError, match="non-HTTPS"):
        ReplicateIdmVtonProvider(settings(), transport).generate(REQUEST)


def test_idm_vton_needs_the_licence_acknowledged():
    with pytest.raises(ProviderNotConfiguredError, match="non-commercial"):
        ReplicateIdmVtonProvider(settings(accept_noncommercial_license=False))


# ---------------------------------------------------------------- self-hosted


def test_self_hosted_contract():
    transport, seen = scripted(
        httpx.Response(200, content=RESULT, headers={"content-type": "image/jpeg", "x-model-name": "fashn-vton-1.5"})
    )
    output = SelfHostedProvider(settings(), transport).generate(REQUEST)
    assert output.image == RESULT and output.model_name == "fashn-vton-1.5"
    assert str(seen[0].url) == "https://gpu.example.com/v1/try-on" and b'name="area"' in seen[0].content


def test_self_hosted_rejects_a_non_image_answer():
    transport, _ = scripted(ok(detail="hello"))
    with pytest.raises(ProviderError):
        SelfHostedProvider(settings(), transport).generate(REQUEST)


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (httpx.Response(401, json={"error": "UnauthorizedAccess"}), "provider_auth"),
        (httpx.Response(402), "provider_credits"),
        (httpx.Response(429), "provider_busy"),
        (httpx.Response(500, text="stack trace"), "provider_http_error"),
        (httpx.ConnectError("refused"), "unreachable"),
        (httpx.ReadTimeout("slow"), "timeout"),
    ],
)
def test_transport_failures_become_provider_errors(answer, code):
    for provider in (FashnProvider, ReplicateIdmVtonProvider, SelfHostedProvider):
        transport, _ = scripted(answer)
        with pytest.raises(ProviderError) as error:
            provider(settings(), transport).generate(REQUEST)
        assert error.value.code == code
        assert "stack trace" not in error.value.public_message


# ---------------------------------------------------------------- selection


@pytest.mark.parametrize(
    ("env", "name"),
    [
        ({}, None),
        ({"TRYON_PROVIDER": "fashn"}, None),
        ({"TRYON_PROVIDER": "fashn", "FASHN_API_KEY": "k"}, "fashn"),
        ({"TRYON_PROVIDER": "replicate_idm_vton", "REPLICATE_API_TOKEN": "k"}, None),
        (
            {
                "TRYON_PROVIDER": "self_hosted",
                "INFERENCE_SERVICE_URL": "https://x.example",
                "INFERENCE_SERVICE_TOKEN": "k",
            },
            "self_hosted",
        ),
    ],
)
def test_registry_disables_incomplete_configuration(monkeypatch, env, name):
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    get_provider_state.cache_clear()
    state = get_provider_state()
    assert (state.provider.name if state.provider else None) == name
    assert bool(state.reason) == (name is None)
