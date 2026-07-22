from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient

from app.models import User, UserRole


@pytest.mark.asyncio
async def test_employee_cannot_get_users(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await employee_factory()

    response = await client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403

    assert response.json() == {"detail": "Недостаточно прав"}


@pytest.mark.asyncio
async def test_admin_can_get_users(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    admin, token = await admin_factory()

    assert admin.role == UserRole.ADMIN

    response = await client.get(
        "/api/v1/users", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data) == 1
    assert response_data[0]["username"] == "admin"
    assert response_data[0]["role"] == "admin"
    assert "password" not in response_data[0]
    assert "hashed_password" not in response_data[0]


@pytest.mark.asyncio
async def test_get_users_without_token_returns_401(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/users")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
