"""Chooses the try-on provider from settings. To add one, implement the interface and register it here."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache

from app.ai.base import ProviderNotConfiguredError, VirtualTryOnProvider
from app.ai.providers.fashn import FashnProvider
from app.ai.providers.replicate_idm_vton import ReplicateIdmVtonProvider
from app.ai.providers.self_hosted import SelfHostedProvider
from app.core.config import get_settings

logger = logging.getLogger("stylefit.tryon")
PROVIDERS: dict[str, type[VirtualTryOnProvider]] = {
    p.name: p for p in (FashnProvider, ReplicateIdmVtonProvider, SelfHostedProvider)
}


@dataclass(frozen=True, slots=True)
class ProviderState:
    provider: VirtualTryOnProvider | None
    reason: str = ""


@lru_cache
def get_provider_state() -> ProviderState:
    settings = get_settings()
    if settings.tryon_provider == "none":
        return ProviderState(None, "TRYON_PROVIDER is set to none")
    try:
        return ProviderState(PROVIDERS[settings.tryon_provider](settings))
    except ProviderNotConfiguredError as exc:
        logger.warning("Virtual try-on is disabled: %s", exc)
        return ProviderState(None, str(exc))
