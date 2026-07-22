import pytest
from httpx import AsyncClient

from app.core.security import create_access_token, decode_access_token


@pytest.mark.asyncio
async def test_login_returns_access_token(client: AsyncClient) -> None:
    registration_response = await client.post(
        "/api/v1/users",
        json={"username": "alexander", "password": "strong_password_123"},
    )

    assert registration_response.status_code == 201

    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": "alexander", "password": "strong_password_123"},
    )

    assert login_response.status_code == 200

    response_data = login_response.json()

    assert response_data["token_type"] == "bearer"
    assert isinstance(response_data["access_token"], str)

    token_subject = decode_access_token(response_data["access_token"])

    assert token_subject == "alexander"


@pytest.mark.asyncio
async def test_login_with_wrong_password_returns_401(
    client: AsyncClient,
) -> None:
    registration_response = await client.post(
        "/api/v1/users",
        json={"username": "alexander", "password": "strong_password_123"},
    )

    assert registration_response.status_code == 201

    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": "alexander", "password": "wrong_password"},
    )

    assert login_response.status_code == 401

    assert login_response.json() == {"detail": "Неверный логин или пароль"}

    assert login_response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_login_with_unknown_username_returns_401(
    client: AsyncClient,
) -> None:
    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": "unknown_user", "password": "strong_password_123"},
    )

    assert login_response.status_code == 401

    assert login_response.json() == {"detail": "Неверный логин или пароль"}


@pytest.mark.asyncio
async def test_get_current_user(client: AsyncClient) -> None:
    registration_response = await client.post(
        "/api/v1/users",
        json={"username": "alexander", "password": "strong_password_123"},
    )

    assert registration_response.status_code == 201

    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": "alexander", "password": "strong_password_123"},
    )

    assert login_response.status_code == 200

    access_token = login_response.json()["access_token"]

    current_user_response = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {access_token}"}
    )

    assert current_user_response.status_code == 200

    response_data = current_user_response.json()

    assert response_data["username"] == "alexander"
    assert response_data["role"] == "employee"
    assert response_data["is_active"] is True
    assert "password" not in response_data
    assert "hashed_password" not in response_data


@pytest.mark.asyncio
async def test_get_current_user_without_token_returns_401(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/users/me")

    assert response.status_code == 401

    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_get_current_user_with_invalid_token_returns_401(
    client: AsyncClient,
) -> None:
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )

    assert response.status_code == 401

    assert response.json() == {"detail": "Не удалось проверить учётные данные"}

    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_token_for_unknown_user_returns_401(client: AsyncClient) -> None:

    token = create_access_token(subject="unknown_user")

    response = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401

    assert response.json() == {"detail": "Не удалось проверить учётные данные"}
