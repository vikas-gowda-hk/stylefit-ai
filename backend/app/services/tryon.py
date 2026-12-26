"""Virtual try-on workflow: validate, store privately, generate on a worker thread, expire."""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.ai.base import NOT_CONFIGURED_MESSAGE, ProviderError, TryOnRequest, VirtualTryOnProvider
from app.ai.photo_checks import check_photo
from app.ai.registry import get_provider_state
from app.core.config import get_settings
from app.core.database import get_session_factory
from app.core.exceptions import ConflictError, InvalidInputError, NotFoundError, ServiceUnavailableError
from app.core.rate_limit import enforce
from app.core.security import utcnow
from app.models import Category, GarmentArea, Product, TryOnResult, TryOnSession, TryOnStatus, TryOnUsage, User
from app.schemas.tryon import PhotoCheckOut, PhotoValidationOut, TryOnOut, TryOnServiceOut
from app.services import catalogue
from app.services.storage import get_storage
from app.utils.images import CleanImage, clean_photo, flatten, garment_for_model, open_image, to_jpeg

logger = logging.getLogger("stylefit.tryon")
OPEN = (TryOnStatus.QUEUED, TryOnStatus.PROCESSING)
INTERRUPTED = "The try-on was interrupted before it finished. Try again."


def service_info() -> TryOnServiceOut:
    settings, state = get_settings(), get_provider_state()
    provider = state.provider
    return TryOnServiceOut(
        configured=provider is not None,
        message="AI Virtual Try-On is ready." if provider else NOT_CONFIGURED_MESSAGE,
        provider=provider.name if provider else None,
        model_name=provider.model_name if provider else None,
        license_note=provider.license_note if provider else None,
        unsaved_retention_hours=settings.unsaved_tryon_retention_hours,
        saved_retention_days=settings.saved_tryon_retention_days,
        max_upload_mb=settings.max_upload_mb,
        min_width=settings.min_photo_width,
        min_height=settings.min_photo_height,
    )


def validate_photo(data: bytes, area: GarmentArea) -> tuple[CleanImage, PhotoValidationOut]:
    settings = get_settings()
    photo = clean_photo(data, (settings.min_photo_width, settings.min_photo_height))
    checks = check_photo(photo.data, area)
    return photo, PhotoValidationOut(
        ok=not any(c.blocking for c in checks),
        width=photo.width,
        height=photo.height,
        checks=[PhotoCheckOut(code=c.code, message=c.message, blocking=c.blocking) for c in checks],
    )


def require_provider() -> VirtualTryOnProvider:
    provider = get_provider_state().provider
    if provider is None:
        raise ServiceUnavailableError(NOT_CONFIGURED_MESSAGE, code="tryon_not_configured")
    return provider


def create_session(
    db: Session, user: User, product_ref: str, area: GarmentArea, photo_data: bytes, consent: bool
) -> TryOnSession:
    provider = require_provider()
    if not consent:
        raise InvalidInputError(
            "Agree to photo processing before you continue.",
            code="consent_required",
            fields={"consent": "Tick the box to continue."},
        )
    product = catalogue.require_product(db, product_ref)
    if not product.images:
        raise InvalidInputError("This product has no image to try on.")
    photo, validation = validate_photo(photo_data, area)
    if blocking := next((c for c in validation.checks if c.blocking), None):
        raise InvalidInputError(blocking.message, code=blocking.code, fields={"photo": blocking.message})

    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    close_stale_sessions(db, user.id)
    if db.scalar(
        select(TryOnSession.id).where(TryOnSession.user_id == user.id, TryOnSession.status.in_(OPEN)).limit(1)
    ):
        raise ConflictError("Your previous try-on is still running. Wait for it to finish.", code="tryon_in_progress")
    enforce("tryon", str(user.id), f"{get_settings().tryon_daily_limit}/day")

    session_id = uuid.uuid4()
    key = f"private/tryon/{user.id}/{session_id}/photo.jpg"
    get_storage().put(key, photo.data, "image/jpeg")
    session = TryOnSession(
        id=session_id,
        user_id=user.id,
        product_id=product.id,
        garment_area=area,
        provider=provider.name,
        photo_key=key,
        consent_at=utcnow(),
        expires_at=_expiry(saved=False),
    )
    db.add_all([session, TryOnUsage(id=session_id, product_id=product.id, provider=provider.name)])
    db.commit()
    return session


def _expiry(saved: bool) -> datetime:
    settings = get_settings()
    return utcnow() + (
        timedelta(days=settings.saved_tryon_retention_days)
        if saved
        else timedelta(hours=settings.unsaved_tryon_retention_hours)
    )


def run_session(session_id: uuid.UUID) -> None:
    """Generate the result. Runs after the HTTP response, with its own database session."""
    with get_session_factory()() as db:
        claimed = db.execute(
            update(TryOnSession)
            .where(TryOnSession.id == session_id, TryOnSession.status == TryOnStatus.QUEUED)
            .values(status=TryOnStatus.PROCESSING)
        )
        db.commit()
        if claimed.rowcount != 1:
            return
        session = db.scalar(_with_product(select(TryOnSession)).where(TryOnSession.id == session_id))
        started = time.monotonic()
        try:
            image, model_name = _generate(session)
        except ProviderError as exc:
            logger.warning("Try-on %s failed: %s", session_id, exc)
            outcome = {
                "status": TryOnStatus.FAILED,
                "error_code": exc.code[:60],
                "error_message": exc.public_message[:300],
            }
        except Exception:
            logger.exception("Try-on %s crashed", session_id)
            outcome = {"status": TryOnStatus.FAILED, "error_code": "internal_error", "error_message": INTERRUPTED}
        else:
            outcome = {"status": TryOnStatus.COMPLETED}
        duration_ms = int((time.monotonic() - started) * 1000)
        db.rollback()  # the user may have deleted the session while the model was working
        db.execute(
            update(TryOnUsage)
            .where(TryOnUsage.id == session_id)
            .values(status=outcome["status"], duration_ms=duration_ms)
        )
        updated = db.execute(
            update(TryOnSession)
            .where(TryOnSession.id == session_id, TryOnSession.status == TryOnStatus.PROCESSING)
            .values(**outcome)
        )
        if updated.rowcount != 1 or outcome["status"] is not TryOnStatus.COMPLETED:
            db.commit()
            return
        key = f"private/tryon/{session.user_id}/{session_id}/result.jpg"
        get_storage().put(key, image.data, "image/jpeg")
        db.add(
            TryOnResult(
                session_id=session_id,
                image_key=key,
                model_name=model_name,
                width=image.width,
                height=image.height,
                duration_ms=duration_ms,
            )
        )
        db.commit()
        logger.info("Try-on %s completed in %.1f s", session_id, duration_ms / 1000)


def _generate(session: TryOnSession) -> tuple[CleanImage, str]:
    provider, storage, product = get_provider_state().provider, get_storage(), session.product
    if provider is None:
        raise ProviderError("not_configured", NOT_CONFIGURED_MESSAGE)
    if product is None or not product.images:
        raise ProviderError("product_removed", "This product was removed while your try-on was waiting.")
    output = provider.generate(
        TryOnRequest(
            person_image=storage.get(session.photo_key),
            garment_image=garment_for_model(storage.get(product.images[0].storage_key)),
            area=session.garment_area,
            garment_description=f"{product.colour_name} {product.name}, {product.material}"[:200],
        )
    )
    try:
        result = flatten(open_image(output.image))
    except InvalidInputError as exc:
        raise ProviderError(
            "bad_response", "The try-on service returned an unreadable image. Try again.", exc.message
        ) from exc
    return CleanImage(to_jpeg(result, 93), result.width, result.height), output.model_name


def close_stale_sessions(db: Session, user_id: uuid.UUID | None = None) -> int:
    """Fail sessions left open by a restart, so nobody waits for a result that will never come."""
    cutoff = utcnow() - timedelta(seconds=get_settings().tryon_timeout_seconds + 120)
    statement = update(TryOnSession).where(TryOnSession.status.in_(OPEN), TryOnSession.updated_at < cutoff)
    if user_id:
        statement = statement.where(TryOnSession.user_id == user_id)
    closed = db.scalars(
        statement.values(status=TryOnStatus.FAILED, error_code="interrupted", error_message=INTERRUPTED).returning(
            TryOnSession.id
        )
    ).all()
    db.execute(update(TryOnUsage).where(TryOnUsage.id.in_(closed)).values(status=TryOnStatus.FAILED))
    db.commit()
    return len(closed)


# ---------------------------------------------------------------- reading and deleting


def _with_product(statement):
    product = joinedload(TryOnSession.product)
    return statement.options(
        joinedload(TryOnSession.result),
        product.joinedload(Product.brand),
        product.joinedload(Product.category).joinedload(Category.parent),
        product.options(selectinload(Product.images), selectinload(Product.sizes)),
    )


def to_out(session: TryOnSession) -> TryOnOut:
    result = session.result
    return TryOnOut(
        id=session.id,
        status=session.status,
        garment_area=session.garment_area,
        provider=session.provider,
        model_name=result.model_name if result else None,
        product=catalogue.to_card(session.product) if session.product else None,
        has_result=result is not None,
        result_width=result.width if result else None,
        result_height=result.height if result else None,
        duration_ms=result.duration_ms if result else None,
        error_message=session.error_message,
        is_saved=session.is_saved,
        expires_at=session.expires_at,
        created_at=session.created_at,
    )


def require_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> TryOnSession:
    """Another user's session is reported as missing, not forbidden, so ids cannot be probed."""
    session = db.scalar(
        _with_product(select(TryOnSession)).where(TryOnSession.id == session_id, TryOnSession.user_id == user_id)
    )
    if session is None:
        raise NotFoundError("Try-on not found.")
    if session.status in OPEN and close_stale_sessions(db, user_id):
        db.refresh(session)
    return session


def history(
    db: Session, user_id: uuid.UUID, saved_only: bool, page: int, page_size: int
) -> tuple[list[TryOnSession], int]:
    where = [TryOnSession.user_id == user_id] + ([TryOnSession.is_saved] if saved_only else [])
    total = db.scalar(select(func.count()).select_from(TryOnSession).where(*where)) or 0
    rows = db.scalars(
        _with_product(select(TryOnSession))
        .where(*where)
        .order_by(TryOnSession.created_at.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return list(rows), total


def read_image(db: Session, user_id: uuid.UUID, session_id: uuid.UUID, kind: str) -> bytes:
    session = require_session(db, user_id, session_id)
    if kind == "photo":
        return get_storage().get(session.photo_key)
    if session.result is None:
        raise NotFoundError("This try-on has no result yet.")
    return get_storage().get(session.result.image_key)


def set_saved(db: Session, user_id: uuid.UUID, session_id: uuid.UUID, saved: bool) -> TryOnSession:
    session = require_session(db, user_id, session_id)
    if saved and session.status is not TryOnStatus.COMPLETED:
        raise ConflictError("Only finished try-ons can be saved.")
    session.is_saved, session.expires_at = saved, _expiry(saved)
    db.commit()
    return session


def _delete(db: Session, sessions: list[TryOnSession]) -> int:
    keys = [key for s in sessions for key in (s.photo_key, s.result.image_key if s.result else None) if key]
    for session in sessions:
        db.delete(session)
    db.commit()
    for key in keys:
        get_storage().delete(key)
    return len(sessions)


def delete_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> None:
    _delete(db, [require_session(db, user_id, session_id)])


def delete_history(db: Session, user_id: uuid.UUID) -> int:
    return _delete(
        db,
        list(
            db.scalars(
                select(TryOnSession).where(TryOnSession.user_id == user_id).options(joinedload(TryOnSession.result))
            )
        ),
    )


def purge_expired(db: Session) -> int:
    """Apply the retention policy: delete expired photos, results and their rows."""
    expired = (
        select(TryOnSession)
        .where(TryOnSession.expires_at <= utcnow())
        .options(joinedload(TryOnSession.result))
        .limit(500)
    )
    return _delete(db, list(db.scalars(expired)))
