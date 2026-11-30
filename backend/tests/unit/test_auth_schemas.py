"""Normalização e erros dos schemas de cadastro e recuperação de senha."""

import pytest
from pydantic import ValidationError

from src.modules.auth.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
)


def request_for(schema, email):
    if schema is RegisterRequest:
        return schema(
            username="maria",
            email=email,
            password="Senha@123",
            emergency_contacts=[
                {"name": "Contato", "phone": "11987654321", "is_primary": True}
            ],
        )
    return schema(email=email)


@pytest.mark.parametrize("schema", [RegisterRequest, ForgotPasswordRequest])
@pytest.mark.parametrize(
    "email,expected",
    [
        ("  Maria@Email.COM \n", "maria@email.com"),
        ("MARIA+TAG@EXAMPLE.COM", "maria+tag@example.com"),
        ("a" * 242 + "@example.com", "a" * 242 + "@example.com"),
    ],
)
def test_email_normalization(schema, email, expected):
    assert request_for(schema, email).email == expected


@pytest.mark.parametrize("schema", [RegisterRequest, ForgotPasswordRequest])
@pytest.mark.parametrize(
    "email", ["", "   ", "sem-arroba", "maria@email", "a b@example.com"]
)
def test_email_validation_preserves_message(schema, email):
    with pytest.raises(ValidationError) as error:
        request_for(schema, email)
    detail = error.value.errors()[0]
    assert detail["loc"] == ("email",)
    assert detail["type"] == "value_error"
    assert detail["msg"] == "Value error, E-mail inválido."


@pytest.mark.parametrize("schema", [RegisterRequest, ForgotPasswordRequest])
def test_email_length_is_checked_before_trimming(schema):
    with pytest.raises(ValidationError) as error:
        request_for(schema, " " + "a" * 242 + "@example.com")
    assert error.value.errors()[0]["type"] == "string_too_long"
    assert error.value.errors()[0]["loc"] == ("email",)


def test_login_preserves_credential_input():
    payload = LoginRequest(email="  Maria@Email.COM  ", password="  Senha@123  ")
    assert payload.email == "  Maria@Email.COM  "
    assert payload.password == "  Senha@123  "
