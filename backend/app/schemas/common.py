from __future__ import annotations

import re
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, PlainSerializer, StringConstraints

Money = Annotated[Decimal, PlainSerializer(float, return_type=float)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Message(ApiModel):
    message: str


class Page[T](ApiModel):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def build(cls, items: list, total: int, page: int, page_size: int) -> Page:
        return cls(items=items, total=total, page=page, page_size=page_size, pages=max(1, -(-total // page_size)))


def _phone(value: str) -> str:
    compact = re.sub(r"[\s()-]", "", value)
    if not re.fullmatch(r"\+?[0-9]{10,14}", compact):
        raise ValueError("Enter a valid phone number with 10 to 14 digits.")
    return compact


def _password(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Use at least 8 characters.")
    if len(value) > 128:
        raise ValueError("Use at most 128 characters.")
    if not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
        raise ValueError("Include at least one letter and one number.")
    return value


Phone = Annotated[str, AfterValidator(_phone)]
NewPassword = Annotated[str, AfterValidator(_password)]
