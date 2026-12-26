from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.models.user import UserRole
from app.schemas.common import ApiModel, Email, InputModel, NewPassword, Phone, ShortText

Audience = Literal["men", "women", "unisex"]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class RegisterIn(InputModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    email: Email
    phone: Phone | None = None
    password: NewPassword
    confirm_password: str

    @model_validator(mode="after")
    def _passwords_match(self) -> RegisterIn:
        if self.password != self.confirm_password:
            raise ValueError("The two passwords do not match.")
        return self


class LoginIn(InputModel):
    email: Email
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordIn(InputModel):
    email: Email


class ResetPasswordIn(InputModel):
    token: str = Field(min_length=20, max_length=200)
    password: NewPassword


class TokenIn(InputModel):
    token: str = Field(min_length=20, max_length=200)


class ChangePasswordIn(InputModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: NewPassword


class DeleteAccountIn(InputModel):
    password: str = Field(min_length=1, max_length=128)


class ProfileOut(ApiModel):
    shopping_for: Audience | None
    height_cm: int | None
    weight_kg: int | None
    preferred_size: str | None
    location: str | None
    has_photo: bool


class UserOut(ApiModel):
    id: uuid.UUID
    email: str
    full_name: str
    phone: str | None
    role: UserRole
    email_verified: bool
    created_at: datetime
    profile: ProfileOut


class SessionOut(ApiModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class RegisterOut(ApiModel):
    """`session` is null when the email address must be verified before signing in."""

    message: str
    session: SessionOut | None


class UserUpdateIn(InputModel):
    full_name: ShortText | None = None
    phone: Phone | None = None
    email: Email | None = None
    current_password: str | None = Field(None, max_length=128)
    shopping_for: Audience | None = None
    height_cm: int | None = Field(None, ge=90, le=250)
    weight_kg: int | None = Field(None, ge=20, le=300)
    preferred_size: str | None = Field(None, max_length=16)
    location: str | None = Field(None, max_length=120)


class PreferencesIO(InputModel):
    styles: list[Tag] = Field(default_factory=list, max_length=20)
    colours: list[Tag] = Field(default_factory=list, max_length=20)
    brands: list[Tag] = Field(default_factory=list, max_length=20)
    categories: list[Tag] = Field(default_factory=list, max_length=20)


class AddressIn(InputModel):
    full_name: ShortText
    phone: Phone
    line1: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
    line2: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None = None
    city: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    state: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    pincode: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[1-9][0-9]{5}$")]
    is_default: bool = False


class AddressOut(ApiModel):
    id: uuid.UUID
    full_name: str
    phone: str
    line1: str
    line2: str | None
    city: str
    state: str
    pincode: str
    is_default: bool
