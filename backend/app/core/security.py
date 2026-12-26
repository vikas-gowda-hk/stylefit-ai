"""Password hashing and token primitives."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

ALGORITHM = "HS256"
_hasher = PasswordHasher()
# Verified when an email is unknown, so response time does not reveal which accounts exist.
_DUMMY_HASH = _hasher.hash("timing-equaliser")


def utcnow() -> datetime:
    return datetime.now(UTC)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        matches = _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return matches and password_hash is not None


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def create_access_token(user_id: uuid.UUID, role: str) -> tuple[str, int]:
    settings = get_settings()
    now = utcnow()
    lifetime = timedelta(minutes=settings.access_token_minutes)
    payload = {"sub": str(user_id), "role": role, "type": "access", "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, settings.jwt_secret.get_secret_value(), ALGORITHM), int(lifetime.total_seconds())


def decode_access_token(token: str) -> uuid.UUID:
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            [ALGORITHM],
            options={"require": ["exp", "sub", "type"]},
        )
        if payload["type"] != "access":
            raise UnauthorizedError("Sign in to continue.")
        return uuid.UUID(payload["sub"])
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Your session expired. Sign in again.", code="token_expired") from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError("Sign in to continue.") from exc


def new_opaque_token() -> tuple[str, str]:
    """Return (raw token for the user, digest for the database)."""
    raw = secrets.token_urlsafe(48)
    return raw, digest(raw)


def digest(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()
