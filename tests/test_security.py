from datetime import timedelta

import pytest

from app.core.security import (
    TokenValidationError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password() -> None:
    password = "strong_password_123"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert hashed_password.startswith("$argon2")

    assert verify_password(password, hashed_password) is True

    assert verify_password("wrong_password", hashed_password) is False


def test_create_and_decode_access_token() -> None:
    username = "alexander"

    token = create_access_token(subject=username)

    decoded_subject = decode_access_token(token)

    assert isinstance(token, str)
    assert token.count(".") == 2
    assert decoded_subject == username


def test_cannot_decode_invalid_access_token() -> None:
    with pytest.raises(TokenValidationError):
        decode_access_token("invalid.jwt.token")


def test_cannot_decode_expired_access_token() -> None:
    token = create_access_token(
        subject="alexander", expires_delta=timedelta(seconds=-1)
    )

    with pytest.raises(TokenValidationError):
        decode_access_token(token)
