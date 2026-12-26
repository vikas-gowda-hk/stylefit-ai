"""The contract every virtual try-on provider implements."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models.catalogue import GarmentArea

NOT_CONFIGURED_MESSAGE = "AI Virtual Try-On is not configured. Please configure the inference provider."


@dataclass(frozen=True, slots=True)
class TryOnRequest:
    person_image: bytes  # JPEG, EXIF removed
    garment_image: bytes  # JPEG on a plain background
    area: GarmentArea
    garment_description: str


@dataclass(frozen=True, slots=True)
class TryOnOutput:
    image: bytes
    model_name: str


class ProviderError(Exception):
    """A failed generation. `public_message` is shown to the user; `detail` only reaches the logs."""

    def __init__(self, code: str, public_message: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail or public_message}")
        self.code = code
        self.public_message = public_message


class ProviderNotConfiguredError(Exception):
    """Raised at construction time when required settings are missing."""


class VirtualTryOnProvider(ABC):
    """Turns a person photo and a garment image into one generated image.

    `generate` is synchronous and may block for minutes; the service runs it on a worker thread.
    Implementations must raise `ProviderError` for every expected failure and must never return
    an input image or a stand-in as if it were a generated result.
    """

    name: str
    model_name: str
    license_note: str

    @abstractmethod
    def generate(self, request: TryOnRequest) -> TryOnOutput: ...
