"""FASHN hosted API (https://docs.fashn.ai): POST /run, then poll GET /status/{id}."""

from __future__ import annotations

import httpx

from app.ai.base import ProviderError, ProviderNotConfiguredError, TryOnOutput, TryOnRequest, VirtualTryOnProvider
from app.ai.http import FAILED, call, data_uri, decode_data_uri, download, json_body, poll
from app.core.config import Settings
from app.models.catalogue import GarmentArea

CATEGORY = {GarmentArea.UPPER_BODY: "tops", GarmentArea.LOWER_BODY: "bottoms", GarmentArea.FULL_BODY: "one-pieces"}
FAILURE_STATES = {"failed", "canceled", "time_out"}
MESSAGES = {
    "PoseError": "We could not find a clear body pose in your photo. Use a front-facing photo with your body in view.",
    "ContentModerationError": "The try-on service declined this photo. Use a different, fully clothed photo.",
}


class FashnProvider(VirtualTryOnProvider):
    name = "fashn"
    license_note = "Commercial hosted API. Usage is billed by FASHN under its own terms."

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        key = settings.fashn_api_key.get_secret_value()
        if not key:
            raise ProviderNotConfiguredError("FASHN_API_KEY is not set")
        self.model_name = settings.fashn_model_name
        self._settings = settings
        self._headers = {"Authorization": f"Bearer {key}"}
        self._transport = transport

    def generate(self, request: TryOnRequest) -> TryOnOutput:
        base = self._settings.fashn_base_url.rstrip("/")
        payload = {
            "model_name": self.model_name,
            "inputs": {
                "model_image": data_uri(request.person_image),
                "garment_image": data_uri(request.garment_image),
                "category": CATEGORY[request.area],
                "garment_photo_type": "auto",
                "output_format": "jpeg",
                # Results come back inline, so they are never placed on the provider's CDN.
                "return_base64": True,
            },
        }
        with httpx.Client(timeout=60, transport=self._transport) as client:
            job = json_body(call(client, "POST", f"{base}/run", headers=self._headers, json=payload))
            job_id = job.get("id")
            if not job_id:
                raise ProviderError("bad_response", FAILED, f"no job id in response: {job.get('error')}")
            body = poll(
                lambda: json_body(call(client, "GET", f"{base}/status/{job_id}", headers=self._headers)),
                lambda b: b.get("status") == "completed" or b.get("status") in FAILURE_STATES,
                self._settings.tryon_timeout_seconds,
                self._settings.tryon_poll_seconds,
            )
            if body["status"] != "completed":
                error = body.get("error") if isinstance(body.get("error"), dict) else {}
                name = str(error.get("name", body["status"]))
                raise ProviderError(f"fashn_{name}"[:60], MESSAGES.get(name, FAILED), str(error.get("message", "")))
            output = body.get("output") or []
            if not output:
                raise ProviderError("bad_response", FAILED, "completed without an output")
            first = str(output[0])
            image = decode_data_uri(first) if first.startswith("data:") else download(client, first)
        return TryOnOutput(image=image, model_name=self.model_name)
