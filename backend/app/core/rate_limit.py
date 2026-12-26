"""Moving-window rate limits, applied as route dependencies."""

from __future__ import annotations

import math
import time
from functools import lru_cache

from fastapi import Request
from limits import parse
from limits.storage import storage_from_string
from limits.strategies import MovingWindowRateLimiter

from app.core.config import get_settings
from app.core.exceptions import RateLimitedError


@lru_cache
def get_limiter() -> MovingWindowRateLimiter:
    return MovingWindowRateLimiter(storage_from_string(get_settings().rate_limit_storage_uri))


def client_ip(request: Request) -> str:
    """The caller's address. X-Forwarded-For is read only up to the number of proxies we trust."""
    hops = get_settings().trusted_proxy_hops
    forwarded = [part.strip() for part in request.headers.get("x-forwarded-for", "").split(",") if part.strip()]
    if hops and len(forwarded) >= hops:
        return forwarded[-hops]
    return request.client.host if request.client else "unknown"


def enforce(scope: str, identity: str, rule: str) -> None:
    if not get_settings().rate_limit_enabled:
        return
    limiter, limit = get_limiter(), parse(rule)
    if limiter.hit(limit, scope, identity):
        return
    reset = limiter.get_window_stats(limit, scope, identity).reset_time
    wait = max(1, math.ceil(reset - time.time()))
    raise RateLimitedError(f"Too many attempts. Try again in {wait} seconds.", headers={"Retry-After": str(wait)})


def rate_limit(scope: str, rule: str):
    def dependency(request: Request) -> None:
        enforce(scope, client_ip(request), rule)

    return dependency
