"""Our own GPU service (see /inference-service), which runs the open FASHN VTON v1.5 model."""

from __future__ import annotations

import httpx

from app.ai.base import ProviderError, ProviderNotConfiguredError, TryOnOutput, TryOnRequest, VirtualTryOnProvider
from app.ai.http import FAILED, call
from app.core.config import Settings


class SelfHostedProvider(VirtualTryOnProvider):
    name = "self_hosted"
    model_name = "FASHN VTON v1.5"
    license_note = (
        "Apache-2.0 model. Its human-parser dependency inherits the NVIDIA SegFormer licence, "
        "which restricts commercial use: review it before selling with this provider."
    )

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        if not settings.inference_service_url:
            raise ProviderNotConfiguredError("INFERENCE_SERVICE_URL is not set")
        if not settings.inference_service_token.get_secret_value():
            raise ProviderNotConfiguredError("INFERENCE_SERVICE_TOKEN is not set")
        self._settings = settings
        self._transport = transport

    def generate(self, request: TryOnRequest) -> TryOnOutput:
        url = self._settings.inference_service_url.rstrip("/") + "/v1/try-on"
        token = self._settings.inference_service_token.get_secret_value()
        timeout = httpx.Timeout(self._settings.tryon_timeout_seconds, connect=15)
        with httpx.Client(timeout=timeout, transport=self._transport) as client:
            response = call(
                client,
                "POST",
                url,
                headers={"Authorization": f"Bearer {token}"},
                data={"area": request.area.value},
                files={
                    "person": ("person.jpg", request.person_image, "image/jpeg"),
                    "garment": ("garment.jpg", request.garment_image, "image/jpeg"),
                },
            )
        if not response.headers.get("content-type", "").startswith("image/"):
            raise ProviderError("bad_response", FAILED, "inference service did not return an image")
        return TryOnOutput(
            image=response.content, model_name=response.headers.get("x-model-name", self.model_name)[:120]
        )
