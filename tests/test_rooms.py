from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient

from app.models import User


@pytest.mark.asyncio
async def test_admin_can_create_room(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await admin_factory()

    response = await client.post(
        "/api/v1/rooms",
        json={"name": "Орион", "description": "Комната с проектором"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["name"] == "Орион"
    assert response_data["description"] == "Комната с проектором"
    assert response_data["is_active"] is True
    assert isinstance(response_data["id"], int)


@pytest.mark.asyncio
async def test_employee_cannot_create_room(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await employee_factory()

    response = await client.post(
        "/api/v1/rooms",
        json={"name": "Орион", "description": "Комната с проектором"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403

    assert response.json() == {"detail": "Недостаточно прав"}


@pytest.mark.asyncio
async def test_authenticated_user_can_get_rooms(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, admin_token = await admin_factory()

    create_response = await client.post(
        "/api/v1/rooms",
        json={"name": "Орион", "description": "Комната с проектором"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert create_response.status_code == 201

    _, employee_token = await employee_factory()

    response = await client.get(
        "/api/v1/rooms", headers={"Authorization": f"Bearer {employee_token}"}
    )

    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data) == 1
    assert response_data[0]["name"] == "Орион"


@pytest.mark.asyncio
async def test_duplicate_room_returns_409(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await admin_factory()

    room_data = {"name": "Орион", "description": "Комната с проектором"}

    first_response = await client.post(
        "/api/v1/rooms",
        json=room_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    second_response = await client.post(
        "/api/v1/rooms",
        json=room_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": "Комната с таким названием уже существует"
    }


@pytest.mark.asyncio
async def test_admin_can_update_room(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await admin_factory()

    create_response = await client.post(
        "/api/v1/rooms",
        json={"name": "Орион", "description": "Старое описание"},
        headers={"Authorization": f"Bearer {token}"},
    )

    room_id = create_response.json()["id"]

    update_response = await client.patch(
        f"/api/v1/rooms/{room_id}",
        json={"name": "Орион Большой", "description": "Новое описание"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert update_response.status_code == 200

    response_data = update_response.json()

    assert response_data["name"] == "Орион Большой"
    assert response_data["description"] == "Новое описание"


@pytest.mark.asyncio
async def test_admin_can_deactivate_room(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await admin_factory()

    create_response = await client.post(
        "/api/v1/rooms",
        json={"name": "Орион", "description": None},
        headers={"Authorization": f"Bearer {token}"},
    )

    room_id = create_response.json()["id"]

    delete_response = await client.delete(
        f"/api/v1/rooms/{room_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert delete_response.status_code == 204
    assert delete_response.content == b""

    get_response = await client.get(
        f"/api/v1/rooms/{room_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert get_response.status_code == 200
    assert get_response.json()["is_active"] is False


@pytest.mark.asyncio
async def test_room_not_found_returns_404(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await admin_factory()

    response = await client.patch(
        "/api/v1/rooms/999",
        json={"name": "Несуществующая комната"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404

    assert response.json() == {"detail": "Переговорная комната не найдена"}


@pytest.mark.asyncio
async def test_get_rooms_without_token_returns_401(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/v1/rooms")

    assert response.status_code == 401
