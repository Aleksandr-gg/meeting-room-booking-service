import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_user(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/users",
        json={"username": "alexander", "password": "strong_password_123"},
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["username"] == "alexander"
    assert response_data["role"] == "employee"
    assert response_data["is_active"] is True
    assert isinstance(response_data["id"], int)
    assert response_data["created_at"] is not None

    assert "password" not in response_data
    assert "hashed_password" not in response_data


@pytest.mark.asyncio
async def test_cannot_create_duplicate_user(client: AsyncClient) -> None:
    user_data = {"username": "alexander", "password": "strong_password_123"}

    first_response = await client.post("/api/v1/users", json=user_data)

    second_response = await client.post("/api/v1/users", json=user_data)

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": ("Пользователь с таким логином уже существует")
    }


@pytest.mark.asyncio
async def test_cannot_create_user_with_short_password(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/users", json={"username": "alexander", "password": "123"}
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_cannot_create_user_with_spaces_in_username(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/users",
        json={"username": "alex ander", "password": "strong_password_123"},
    )

    assert response.status_code == 422

    response_text = str(response.json())

    assert "Логин не должен содержать пробелы" in response_text
