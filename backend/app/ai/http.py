"""HTTP plumbing shared by the providers: timeouts, error mapping and safe downloads."""

from __future__ import annotations

import base64
import binascii
import time
from collections.abc import Callable
from typing import Any
from urllib.parse import urlparse

import httpx

from app.ai.base import ProviderError

MAX_RESULT_BYTES = 25 * 1024 * 1024
BUSY = "The try-on service is busy right now. Try again in a minute."
FAILED = "The try-on could not be generated. Try again, or use a different photo."


def data_uri(image: bytes, mime: str = "image/jpeg") -> str:
    return f"data:{mime};base64,{base64.b64encode(image).decode()}"


def decode_data_uri(value: str) -> bytes:
    try:
        return base64.b64decode(value.split(",", 1)[-1], validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ProviderError("bad_response", FAILED, "provider returned invalid base64") from exc


def call(client: httpx.Client, method: str, url: str, **kwargs: Any) -> httpx.Response:
    """Send a request and translate transport and HTTP failures into ProviderError."""
    try:
        response = client.request(method, url, **kwargs)
    except httpx.TimeoutException as exc:
        raise ProviderError("timeout", "The try-on service took too long to respond. Try again.", str(exc)) from exc
    except httpx.HTTPError as exc:
        raise ProviderError(
            "unreachable", "The try-on service could not be reached. Try again later.", str(exc)
        ) from exc
    if response.is_success:
        return response
    detail = f"HTTP {response.status_code} from {urlparse(url).hostname}: {response.text[:300]}"
    if response.status_code in (401, 403):
        raise ProviderError(
            "provider_auth", "The try-on service rejected our credentials. The site owner needs to check them.", detail
        )
    if response.status_code == 402:
        raise ProviderError(
            "provider_credits", "The try-on service has run out of credits. The site owner needs to top up.", detail
        )
    if response.status_code == 429:
        raise ProviderError("provider_busy", BUSY, detail)
    raise ProviderError("provider_http_error", FAILED, detail)


def json_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError as exc:
        raise ProviderError("bad_response", FAILED, "provider returned a non-JSON body") from exc
    if not isinstance(body, dict):
        raise ProviderError("bad_response", FAILED, "provider returned an unexpected JSON shape")
    return body


def poll(
    fetch: Callable[[], dict[str, Any]], is_done: Callable[[dict[str, Any]], bool], timeout: float, interval: float
) -> dict[str, Any]:
    """Call `fetch` until `is_done`, giving up after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while True:
        body = fetch()
        if is_done(body):
            return body
        if time.monotonic() + interval > deadline:
            raise ProviderError(
                "timeout", "The try-on took too long and was stopped. Try again.", f"no result after {timeout:.0f}s"
            )
        time.sleep(interval)


def download(client: httpx.Client, url: str, headers: dict[str, str] | None = None) -> bytes:
    """Fetch a generated image over HTTPS with a hard size limit."""
    if urlparse(url).scheme != "https":
        raise ProviderError("bad_response", FAILED, "provider returned a non-HTTPS result URL")
    try:
        with client.stream("GET", url, headers=headers, follow_redirects=True) as response:
            if not response.is_success:
                raise ProviderError(
                    "download_failed", FAILED, f"HTTP {response.status_code} while downloading the result"
                )
            chunks, size = [], 0
            for chunk in response.iter_bytes():
                size += len(chunk)
                if size > MAX_RESULT_BYTES:
                    raise ProviderError("bad_response", FAILED, "result image is larger than 25 MB")
                chunks.append(chunk)
    except httpx.HTTPError as exc:
        raise ProviderError("download_failed", FAILED, str(exc)) from exc
    return b"".join(chunks)
