"""IDM-VTON on Replicate (cuuupid/idm-vton). NON-COMMERCIAL USE ONLY: CC BY-NC-SA 4.0."""

from __future__ import annotations

from urllib.parse import urlparse

import httpx

from app.ai.base import ProviderError, ProviderNotConfiguredError, TryOnOutput, TryOnRequest, VirtualTryOnProvider
from app.ai.http import FAILED, call, data_uri, download, json_body, poll
from app.core.config import Settings
from app.models.catalogue import GarmentArea
from app.utils.images import fit_jpeg

CATEGORY = {
    GarmentArea.UPPER_BODY: "upper_body",
    GarmentArea.LOWER_BODY: "lower_body",
    GarmentArea.FULL_BODY: "dresses",
}
MAX_INLINE_BYTES = 180 * 1024  # stays under Replicate's 256 KB data-URI guidance once base64 encoded
FINAL = {"succeeded", "failed", "canceled"}


class ReplicateIdmVtonProvider(VirtualTryOnProvider):
    name = "replicate_idm_vton"
    model_name = "IDM-VTON"
    license_note = "CC BY-NC-SA 4.0: academic and personal use only, never in a commercial shop."

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        token = settings.replicate_api_token.get_secret_value()
        if not token:
            raise ProviderNotConfiguredError("REPLICATE_API_TOKEN is not set")
        if not settings.accept_noncommercial_license:
            raise ProviderNotConfiguredError(
                "IDM-VTON is licensed for non-commercial use only. Set ACCEPT_NONCOMMERCIAL_LICENSE=true to confirm your use qualifies"
            )
        self._settings = settings
        self._headers = {"Authorization": f"Bearer {token}"}
        self._transport = transport

    def generate(self, request: TryOnRequest) -> TryOnOutput:
        base = self._settings.replicate_base_url.rstrip("/")
        payload = {
            "version": self._settings.replicate_idm_vton_version,
            "input": {
                "human_img": data_uri(fit_jpeg(request.person_image, (768, 1024), MAX_INLINE_BYTES)),
                "garm_img": data_uri(fit_jpeg(request.garment_image, (768, 1024), MAX_INLINE_BYTES)),
                "garment_des": request.garment_description,
                "category": CATEGORY[request.area],
                "crop": True,
            },
        }
        with httpx.Client(timeout=60, transport=self._transport) as client:
            job = json_body(call(client, "POST", f"{base}/predictions", headers=self._headers, json=payload))
            job_id = job.get("id")
            if not job_id:
                raise ProviderError("bad_response", FAILED, "no prediction id in response")
            body = (
                job
                if job.get("status") in FINAL
                else poll(
                    lambda: json_body(call(client, "GET", f"{base}/predictions/{job_id}", headers=self._headers)),
                    lambda b: b.get("status") in FINAL,
                    self._settings.tryon_timeout_seconds,
                    self._settings.tryon_poll_seconds,
                )
            )
            if body["status"] != "succeeded":
                raise ProviderError(f"replicate_{body['status']}", FAILED, str(body.get("error"))[:300])
            output = body.get("output")
            url = output[0] if isinstance(output, list) and output else output
            if not isinstance(url, str):
                raise ProviderError("bad_response", FAILED, "succeeded without an output URL")
            # The token goes only to Replicate's own hosts, never to an arbitrary result URL.
            host = urlparse(url).hostname or ""
            trusted = host.endswith((".replicate.delivery", ".replicate.com")) or host in (
                "replicate.delivery",
                "replicate.com",
            )
            image = download(client, url, self._headers if trusted else None)
        return TryOnOutput(image=image, model_name=self.model_name)
