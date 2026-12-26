from __future__ import annotations

import uuid
from datetime import datetime

from app.models.catalogue import GarmentArea
from app.models.tryon import TryOnStatus
from app.schemas.catalogue import ProductCard
from app.schemas.common import ApiModel, InputModel


class TryOnServiceOut(ApiModel):
    configured: bool
    message: str
    provider: str | None
    model_name: str | None
    license_note: str | None
    unsaved_retention_hours: int
    saved_retention_days: int
    max_upload_mb: int
    min_width: int
    min_height: int


class PhotoCheckOut(ApiModel):
    code: str
    message: str
    blocking: bool


class PhotoValidationOut(ApiModel):
    ok: bool
    width: int
    height: int
    checks: list[PhotoCheckOut]


class TryOnOut(ApiModel):
    id: uuid.UUID
    status: TryOnStatus
    garment_area: GarmentArea
    provider: str
    model_name: str | None
    product: ProductCard | None
    has_result: bool
    result_width: int | None
    result_height: int | None
    duration_ms: int | None
    error_message: str | None
    is_saved: bool
    expires_at: datetime
    created_at: datetime


class TryOnSaveIn(InputModel):
    saved: bool
