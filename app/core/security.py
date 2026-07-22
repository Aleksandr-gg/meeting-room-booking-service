from datetime import UTC, datetime, timedelta

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hash = PasswordHash.recommended()
settings = get_settings()


class TokenValidationError(Exception):
    """JWT-токен отсутствует, повреждён или просрочен."""


def hash_password(password: str) -> str:
    """Создаёт безопасный Argon2-хеш пароля.

    Args:
        password: Пароль в открытом виде.

    Returns:
        Строка с хешем пароля.
    """
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет соответствие пароля сохранённому хешу.

    Args:
        plain_password: Пароль в открытом виде.
        hashed_password: Хеш пароля из базы данных.

    Returns:
        True, если пароль соответствует хешу, иначе False.
    """
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(
    subject: str, expires_delta: timedelta | None = None
) -> str:
    """Создаёт JWT access-токен.

    Args:
        subject: Значение claim sub, идентифицирующее пользователя.
        expires_delta: Необязательный срок действия токена.

    Returns:
        Подписанный JWT-токен.
    """
    if expires_delta is None:
        expires_delta = timedelta(
            minutes=settings.jwt_access_token_expire_minutes
        )

    expires_at = datetime.now(UTC) + expires_delta

    payload = {"sub": subject, "exp": expires_at}

    return jwt.encode(
        payload=payload,
        key=settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> str:
    """Проверяет JWT-токен и возвращает его subject.

    Проверяются подпись, алгоритм, срок действия и обязательные
    claims sub и exp.

    Args:
        token: JWT-токен.

    Returns:
        Значение claim sub.

    Raises:
        TokenValidationError: Если токен повреждён, просрочен
            или не содержит обязательных claims.
    """
    try:
        payload = jwt.decode(
            jwt=token,
            key=settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp"]},
        )
    except InvalidTokenError as error:
        raise TokenValidationError from error

    subject = payload.get("sub")

    if not isinstance(subject, str) or not subject:
        raise TokenValidationError

    return subject
