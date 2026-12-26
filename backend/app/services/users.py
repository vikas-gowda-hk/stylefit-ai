"""Profiles, preferences, addresses and account deletion."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.exceptions import AppError, ConflictError, ForbiddenError, InvalidInputError, NotFoundError
from app.models import Address, Brand, Category, PreferenceKind, TryOnSession, User, UserPreference, UserRole
from app.schemas.user import AddressIn, PreferencesIO, ProfileOut, UserOut, UserUpdateIn
from app.services import auth
from app.services.storage import get_storage
from app.utils.images import clean_photo

ACCOUNT_FIELDS = {"full_name", "phone"}
PROFILE_FIELDS = {"shopping_for", "height_cm", "weight_kg", "preferred_size", "location"}
MAX_ADDRESSES = 10


def to_user_out(user: User) -> UserOut:
    p = user.profile
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
        email_verified=user.email_verified_at is not None,
        created_at=user.created_at,
        profile=ProfileOut(
            shopping_for=p.shopping_for,
            height_cm=p.height_cm,
            weight_kg=p.weight_kg,
            preferred_size=p.preferred_size,
            location=p.location,
            has_photo=p.photo_key is not None,
        ),
    )


def update_user(db: Session, user: User, data: UserUpdateIn) -> User:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("full_name", "") is None:
        raise InvalidInputError("Enter your name.", fields={"full_name": "Enter your name."})
    new_email = changes.get("email")
    email_changed = bool(new_email) and new_email != user.email
    if email_changed:
        if not security.verify_password(data.current_password or "", user.password_hash):
            raise AppError(
                "Enter your current password to change your email.",
                code="wrong_password",
                fields={"current_password": "Enter your current password."},
            )
        user.email, user.email_verified_at = new_email, None
    for name, value in changes.items():
        if name in ACCOUNT_FIELDS:
            setattr(user, name, value)
        elif name in PROFILE_FIELDS:
            setattr(user.profile, name, value or None)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            "Another account already uses this email.", fields={"email": "This email is already registered."}
        ) from exc
    if email_changed:
        auth.send_verification(db, user)
    return user


def get_preferences(db: Session, user_id: uuid.UUID) -> PreferencesIO:
    grouped: dict[str, list[str]] = {kind: [] for kind in PreferenceKind}
    for row in db.scalars(
        select(UserPreference).where(UserPreference.user_id == user_id).order_by(UserPreference.value)
    ):
        grouped[row.kind].append(row.value)
    return PreferencesIO(
        styles=grouped["style"], colours=grouped["colour"], brands=grouped["brand"], categories=grouped["category"]
    )


def set_preferences(db: Session, user: User, data: PreferencesIO) -> PreferencesIO:
    for field, model, values in (("brands", Brand, data.brands), ("categories", Category, data.categories)):
        unknown = set(values) - set(db.scalars(select(model.slug).where(model.slug.in_(values))))
        if unknown:
            raise InvalidInputError(
                f"Unknown {field}: {', '.join(sorted(unknown))}.", fields={field: "Choose from the list."}
            )
    wanted = (
        {(PreferenceKind.STYLE, v.lower()) for v in data.styles}
        | {(PreferenceKind.COLOUR, v) for v in data.colours}
        | {(PreferenceKind.BRAND, v) for v in data.brands}
        | {(PreferenceKind.CATEGORY, v) for v in data.categories}
    )
    current = {
        (p.kind, p.value): p for p in db.scalars(select(UserPreference).where(UserPreference.user_id == user.id))
    }
    for key, row in current.items():
        if key not in wanted:
            db.delete(row)
    db.add_all(UserPreference(user_id=user.id, kind=kind, value=value) for kind, value in wanted - current.keys())
    db.commit()
    return get_preferences(db, user.id)


def set_photo(db: Session, user: User, data: bytes) -> None:
    photo = clean_photo(data, (160, 160), max_side=640)
    storage, previous = get_storage(), user.profile.photo_key
    key = f"private/profiles/{user.id}/{uuid.uuid4().hex}.jpg"
    storage.put(key, photo.data, "image/jpeg")
    user.profile.photo_key = key
    db.commit()
    if previous:
        storage.delete(previous)


def remove_photo(db: Session, user: User) -> None:
    if key := user.profile.photo_key:
        user.profile.photo_key = None
        db.commit()
        get_storage().delete(key)


# ---------------------------------------------------------------- addresses


def list_addresses(db: Session, user_id: uuid.UUID) -> list[Address]:
    return list(
        db.scalars(
            select(Address).where(Address.user_id == user_id).order_by(Address.is_default.desc(), Address.created_at)
        )
    )


def require_address(db: Session, user_id: uuid.UUID, address_id: uuid.UUID) -> Address:
    address = db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user_id))
    if address is None:
        raise NotFoundError("Address not found.")
    return address


def save_address(
    db: Session, user_id: uuid.UUID, data: AddressIn, address_id: uuid.UUID | None = None, commit: bool = True
) -> Address:
    count = db.scalar(select(func.count()).select_from(Address).where(Address.user_id == user_id)) or 0
    if address_id is None and count >= MAX_ADDRESSES:
        raise InvalidInputError(f"You can save up to {MAX_ADDRESSES} addresses. Delete one first.")
    address = require_address(db, user_id, address_id) if address_id else Address(user_id=user_id)
    for name, value in data.model_dump().items():
        setattr(address, name, value)
    address.is_default = data.is_default or count == 0
    if address.is_default:
        db.execute(update(Address).where(Address.user_id == user_id, Address.id != address_id).values(is_default=False))
    db.add(address)
    db.flush()
    if commit:
        db.commit()
    return address


def delete_address(db: Session, user_id: uuid.UUID, address_id: uuid.UUID) -> None:
    db.delete(require_address(db, user_id, address_id))
    db.commit()


# ---------------------------------------------------------------- deletion


def delete_account(db: Session, user: User, password: str) -> None:
    """Remove the account and every personal file. Orders stay for the books, detached from the user."""
    if not security.verify_password(password, user.password_hash):
        raise AppError(
            "Your password is incorrect.", code="wrong_password", fields={"password": "This is not your password."}
        )
    if user.role is UserRole.ADMIN:
        raise ForbiddenError("Admin accounts cannot be deleted here. Ask another admin to change your role first.")
    keys = [user.profile.photo_key] if user.profile.photo_key else []
    for session in db.scalars(select(TryOnSession).where(TryOnSession.user_id == user.id)):
        keys += [session.photo_key] + ([session.result.image_key] if session.result else [])
    db.delete(user)
    db.commit()
    for key in keys:
        get_storage().delete(key)
