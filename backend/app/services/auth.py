"""Registration, sessions with rotating refresh tokens, email verification and password reset."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.database import get_session_factory
from app.core.exceptions import AppError, ConflictError, ForbiddenError, UnauthorizedError
from app.models import AccountToken, RefreshToken, TokenPurpose, User, UserProfile
from app.schemas.user import RegisterIn
from app.services import email

# Two tabs can refresh at the same moment. A token replayed inside this window is not treated as theft.
REFRESH_GRACE = timedelta(seconds=10)


@dataclass(frozen=True, slots=True)
class IssuedSession:
    user: User
    access_token: str
    expires_in: int
    refresh_token: str


def find_by_email(db: Session, address: str) -> User | None:
    return db.scalar(select(User).where(User.email == address.lower()))


def register(db: Session, data: RegisterIn) -> User:
    user = User(
        email=data.email,
        full_name=data.full_name,
        phone=data.phone,
        password_hash=security.hash_password(data.password),
        profile=UserProfile(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "An account with this email already exists. Sign in instead.",
            code="email_taken",
            fields={"email": "This email is already registered."},
        ) from exc
    send_verification(db, user)
    return user


def authenticate(db: Session, address: str, password: str) -> User:
    user = find_by_email(db, address)
    if not security.verify_password(password, user.password_hash if user else None) or user is None:
        raise UnauthorizedError("The email or password is incorrect.", code="invalid_credentials")
    if not user.is_active:
        raise ForbiddenError(
            "This account has been deactivated. Contact support to restore it.", code="account_disabled"
        )
    if get_settings().require_email_verification and user.email_verified_at is None:
        raise ForbiddenError(
            "Verify your email before signing in. Check your inbox for the link.", code="email_not_verified"
        )
    if security.needs_rehash(user.password_hash):
        user.password_hash = security.hash_password(password)
    user.last_login_at = security.utcnow()
    return user


def issue_session(db: Session, user: User, family_id: uuid.UUID | None = None) -> IssuedSession:
    raw, digest = security.new_opaque_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or uuid.uuid4(),
            token_hash=digest,
            expires_at=security.utcnow() + timedelta(days=get_settings().refresh_token_days),
        )
    )
    db.commit()
    access, expires_in = security.create_access_token(user.id, user.role)
    return IssuedSession(user, access, expires_in, raw)


def refresh(db: Session, raw: str | None) -> IssuedSession:
    expired = UnauthorizedError("Your session expired. Sign in again.", code="session_expired")
    if not raw:
        raise expired
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == security.digest(raw)).with_for_update())
    now = security.utcnow()
    if token is None or token.expires_at <= now:
        raise expired
    if token.revoked_at is not None and now - token.revoked_at > REFRESH_GRACE:
        # An already rotated token came back: assume it was stolen and end the whole session.
        revoke_family(db, token.family_id)
        db.commit()
        raise expired
    if token.revoked_at is not None and not db.scalar(
        select(RefreshToken.id).where(RefreshToken.family_id == token.family_id, RefreshToken.revoked_at.is_(None))
    ):
        raise expired  # signed out, not rotated
    user = db.get(User, token.user_id)
    if user is None or not user.is_active:
        raise expired
    token.revoked_at = token.revoked_at or now
    return issue_session(db, user, token.family_id)


def revoke_family(db: Session, family_id: uuid.UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=security.utcnow())
    )


def logout(db: Session, raw: str | None) -> None:
    if raw and (token := db.scalar(select(RefreshToken).where(RefreshToken.token_hash == security.digest(raw)))):
        revoke_family(db, token.family_id)
        db.commit()


def revoke_all(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=security.utcnow())
    )


def _issue_account_token(db: Session, user: User, purpose: TokenPurpose, lifetime: timedelta) -> str:
    """Only the newest link of each kind works."""
    db.execute(delete(AccountToken).where(AccountToken.user_id == user.id, AccountToken.purpose == purpose))
    raw, digest = security.new_opaque_token()
    db.add(AccountToken(user_id=user.id, purpose=purpose, token_hash=digest, expires_at=security.utcnow() + lifetime))
    db.commit()
    return raw


def _consume(db: Session, raw: str, purpose: TokenPurpose) -> User:
    token = db.scalar(
        select(AccountToken)
        .where(AccountToken.token_hash == security.digest(raw), AccountToken.purpose == purpose)
        .with_for_update()
    )
    if token is None or token.used_at is not None or token.expires_at <= security.utcnow():
        raise AppError("This link is invalid or has expired. Request a new one.", code="invalid_token")
    token.used_at = security.utcnow()
    return db.get_one(User, token.user_id)


def send_verification(db: Session, user: User) -> None:
    token = _issue_account_token(db, user, TokenPurpose.VERIFY_EMAIL, timedelta(hours=get_settings().email_token_hours))
    email.send_verification(user.email, user.full_name, token)


def verify_email(db: Session, raw: str) -> None:
    user = _consume(db, raw, TokenPurpose.VERIFY_EMAIL)
    user.email_verified_at = user.email_verified_at or security.utcnow()
    db.commit()


def request_password_reset(db: Session, address: str) -> None:
    user = find_by_email(db, address)
    if user and user.is_active:
        token = _issue_account_token(
            db, user, TokenPurpose.RESET_PASSWORD, timedelta(minutes=get_settings().password_reset_minutes)
        )
        email.send_password_reset(user.email, user.full_name, token)


def request_password_reset_task(address: str) -> None:
    with get_session_factory()() as db:
        request_password_reset(db, address)


def reset_password(db: Session, raw: str, password: str) -> None:
    user = _consume(db, raw, TokenPurpose.RESET_PASSWORD)
    user.password_hash = security.hash_password(password)
    user.email_verified_at = user.email_verified_at or security.utcnow()  # the link proved access to the inbox
    revoke_all(db, user.id)
    db.commit()


def change_password(db: Session, user: User, current: str, new: str) -> None:
    if not security.verify_password(current, user.password_hash):
        raise AppError(
            "Your current password is incorrect.",
            code="wrong_password",
            fields={"current_password": "This is not your current password."},
        )
    user.password_hash = security.hash_password(new)
    revoke_all(db, user.id)
    db.commit()
