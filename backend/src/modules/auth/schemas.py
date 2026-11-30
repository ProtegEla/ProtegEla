"""Schemas HTTP de autenticação e validações de entrada."""

import re
import uuid
from typing import List

from pydantic import BaseModel, Field, field_validator

_EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_REGEX = re.compile(r"^\+?\d{10,15}$")


def _normalize_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL_REGEX.match(value):
        raise ValueError("E-mail inválido.")
    return value


class LoginRequest(BaseModel):
    email: str = Field(min_length=1)
    password: str = Field(min_length=1, repr=False)


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(BaseModel):
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, repr=False)
    new_password: str = Field(min_length=8, max_length=128, repr=False)


class EmergencyContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    phone: str
    is_primary: bool = False

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        digits = re.sub(r"[\s()\-]", "", value)
        if not _PHONE_REGEX.match(digits):
            raise ValueError(
                "Telefone inválido. Informe DDD + número (ex.: 11987654321)."
            )
        return digits


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)
    emergency_contacts: List[EmergencyContactIn] = Field(default_factory=list, max_length=3)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("emergency_contacts")
    @classmethod
    def validate_single_primary(
        cls, contacts: List[EmergencyContactIn]
    ) -> List[EmergencyContactIn]:
        if contacts and sum(1 for c in contacts if c.is_primary) != 1:
            raise ValueError("Informe exatamente 1 contato de emergência principal.")
        return contacts


class RegisterResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: str
