from __future__ import annotations

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile, status

from app.api.deps import CurrentUser, Db, PageNumber, PageSize
from app.core.rate_limit import rate_limit
from app.models import GarmentArea
from app.schemas.common import Message, Page
from app.schemas.tryon import PhotoValidationOut, TryOnOut, TryOnSaveIn, TryOnServiceOut
from app.services import tryon
from app.utils.images import read_upload

router = APIRouter(prefix="/api/tryon", tags=["Virtual try-on"])


@router.get("/status")
def read_service_status() -> TryOnServiceOut:
    """Whether a provider is configured, plus the upload limits and retention policy."""
    return tryon.service_info()


@router.post("/validate-photo", dependencies=[Depends(rate_limit("validate-photo", "30/minute"))])
def validate_photo(
    photo: Annotated[UploadFile, File()], garment_area: Annotated[GarmentArea, Form()], _: CurrentUser
) -> PhotoValidationOut:
    """Check a photo without storing it or sending it anywhere."""
    return tryon.validate_photo(read_upload(photo), garment_area)[1]


@router.post("", status_code=status.HTTP_202_ACCEPTED, dependencies=[Depends(rate_limit("tryon-create", "10/minute"))])
def create_tryon(
    photo: Annotated[UploadFile, File()],
    product_id: Annotated[str, Form(max_length=160)],
    garment_area: Annotated[GarmentArea, Form()],
    user: CurrentUser,
    db: Db,
    tasks: BackgroundTasks,
    consent: Annotated[bool, Form()] = False,
) -> TryOnOut:
    """Start a try-on. Poll `GET /api/tryon/{id}` until the status is `completed` or `failed`."""
    tryon.require_provider()  # fail before reading the upload
    session = tryon.create_session(db, user, product_id, garment_area, read_upload(photo), consent)
    tasks.add_task(tryon.run_session, session.id)
    return tryon.to_out(tryon.require_session(db, user.id, session.id))


@router.get("/history")
def read_history(
    user: CurrentUser, db: Db, saved: bool = False, page: PageNumber = 1, page_size: PageSize = 12
) -> Page[TryOnOut]:
    """Your try-ons, newest first. `saved=true` returns only saved ones."""
    sessions, total = tryon.history(db, user.id, saved, page, page_size)
    return Page.build([tryon.to_out(s) for s in sessions], total, page, page_size)


@router.delete("/history")
def delete_history(user: CurrentUser, db: Db) -> Message:
    """Permanently delete every photo and result."""
    count = tryon.delete_history(db, user.id)
    return Message(message=f"Deleted {count} try-on{'' if count == 1 else 's'}.")


@router.get("/{session_id}")
def read_tryon(session_id: uuid.UUID, user: CurrentUser, db: Db) -> TryOnOut:
    """The status and details of one try-on."""
    return tryon.to_out(tryon.require_session(db, user.id, session_id))


@router.patch("/{session_id}")
def save_tryon(session_id: uuid.UUID, data: TryOnSaveIn, user: CurrentUser, db: Db) -> TryOnOut:
    """Save or unsave a finished try-on, which changes when it expires."""
    return tryon.to_out(tryon.set_saved(db, user.id, session_id, data.saved))


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tryon(session_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """Permanently delete a try-on with its photo and result."""
    tryon.delete_session(db, user.id, session_id)


@router.get("/{session_id}/{kind}", response_class=Response)
def read_image(session_id: uuid.UUID, kind: Literal["photo", "result"], user: CurrentUser, db: Db) -> Response:
    """The private image itself. Only its owner can fetch it, and it is never cached by proxies."""
    return Response(
        tryon.read_image(db, user.id, session_id, kind),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, no-store"},
    )
