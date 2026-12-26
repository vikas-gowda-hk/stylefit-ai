"""Shared route dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models import User, UserRole

bearer = HTTPBearer(auto_error=False, description="Access token from /api/auth/login")
Db = Annotated[Session, Depends(get_db)]
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def get_current_user(db: Db, credentials: Credentials) -> User:
    """Load the user on every request, so deactivation and role changes apply immediately."""
    if credentials is None:
        raise UnauthorizedError("Sign in to continue.")
    user = db.get(User, decode_access_token(credentials.credentials))
    if user is None or not user.is_active:
        raise UnauthorizedError("Sign in to continue.")
    return user


def get_optional_user(db: Db, credentials: Credentials) -> User | None:
    if credentials is None:
        return None
    try:
        return get_current_user(db, credentials)
    except UnauthorizedError:
        return None


def get_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role is not UserRole.ADMIN:
        raise ForbiddenError("You need an admin account to do this.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
AdminUser = Annotated[User, Depends(get_admin)]
PageNumber = Annotated[int, Query(ge=1, le=10_000)]
PageSize = Annotated[int, Query(ge=1, le=60)]
