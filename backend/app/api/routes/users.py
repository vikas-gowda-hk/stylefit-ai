from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile, status

from app.api.deps import CurrentUser, Db
from app.core.exceptions import NotFoundError
from app.schemas.admin import UserDashboardOut
from app.schemas.user import AddressIn, AddressOut, DeleteAccountIn, PreferencesIO, UserOut, UserUpdateIn
from app.services import dashboard, users
from app.services.storage import get_storage
from app.utils.images import read_upload

router = APIRouter(prefix="/api/users/me", tags=["Users"])
PRIVATE_HEADERS = {"Cache-Control": "private, no-store"}


@router.get("")
def read_me(user: CurrentUser) -> UserOut:
    """Your account and profile."""
    return users.to_user_out(user)


@router.put("")
def update_me(data: UserUpdateIn, user: CurrentUser, db: Db) -> UserOut:
    """Only the fields present in the body change. Send null to clear an optional field."""
    return users.to_user_out(users.update_user(db, user, data))


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(data: DeleteAccountIn, user: CurrentUser, db: Db) -> None:
    """Delete the account, all photographs and all try-on results."""
    users.delete_account(db, user, data.password)


@router.get("/dashboard")
def read_dashboard(user: CurrentUser, db: Db) -> UserDashboardOut:
    """Counts, recent orders, saved try-ons and activity."""
    return dashboard.for_shopper(db, user)


@router.get("/preferences")
def read_preferences(user: CurrentUser, db: Db) -> PreferencesIO:
    """Your styles, colours, brands and categories."""
    return users.get_preferences(db, user.id)


@router.put("/preferences")
def update_preferences(data: PreferencesIO, user: CurrentUser, db: Db) -> PreferencesIO:
    """Replace all preferences."""
    return users.set_preferences(db, user, data)


@router.get("/photo", response_class=Response)
def read_photo(user: CurrentUser) -> Response:
    """Your private profile photo."""
    if not user.profile.photo_key:
        raise NotFoundError("No profile photo.")
    return Response(get_storage().get(user.profile.photo_key), media_type="image/jpeg", headers=PRIVATE_HEADERS)


@router.put("/photo")
def upload_photo(photo: Annotated[UploadFile, File()], user: CurrentUser, db: Db) -> UserOut:
    """Set the profile photo."""
    users.set_photo(db, user, read_upload(photo))
    return users.to_user_out(user)


@router.delete("/photo")
def delete_photo(user: CurrentUser, db: Db) -> UserOut:
    """Remove the profile photo."""
    users.remove_photo(db, user)
    return users.to_user_out(user)


@router.get("/addresses")
def read_addresses(user: CurrentUser, db: Db) -> list[AddressOut]:
    """Your saved addresses, default first."""
    return users.list_addresses(db, user.id)


@router.post("/addresses", status_code=status.HTTP_201_CREATED)
def create_address(data: AddressIn, user: CurrentUser, db: Db) -> AddressOut:
    """Save an address. The first one becomes the default."""
    return users.save_address(db, user.id, data)


@router.put("/addresses/{address_id}")
def update_address(address_id: uuid.UUID, data: AddressIn, user: CurrentUser, db: Db) -> AddressOut:
    """Change an address."""
    return users.save_address(db, user.id, data, address_id)


@router.delete("/addresses/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_address(address_id: uuid.UUID, user: CurrentUser, db: Db) -> None:
    """Delete an address."""
    users.delete_address(db, user.id, address_id)
