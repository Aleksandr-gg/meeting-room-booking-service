from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient

from app.models import Room, User


@pytest.mark.asyncio
async def test_admin_can_create_time_slot(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    _, token = await admin_factory()
    room = await room_factory()

    response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["room_id"] == room.id
    assert response_data["start_time"] == "09:00:00"
    assert response_data["end_time"] == "11:00:00"
    assert response_data["is_active"] is True


@pytest.mark.asyncio
async def test_overlapping_time_slot_returns_409(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    _, token = await admin_factory()
    room = await room_factory()

    first_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    second_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "10:00", "end_time": "12:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": (
            "Временной слот пересекается с существующим активным слотом"
        )
    }


@pytest.mark.asyncio
async def test_adjacent_time_slots_are_allowed(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    _, token = await admin_factory()
    room = await room_factory()

    first_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    second_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "11:00", "end_time": "13:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201


@pytest.mark.asyncio
async def test_employee_cannot_create_time_slot(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    room = await room_factory(description=None)

    _, token = await employee_factory()

    response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_authenticated_user_can_get_time_slots(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    _, admin_token = await admin_factory()
    room = await room_factory()

    create_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert create_response.status_code == 201

    _, employee_token = await employee_factory()

    response = await client.get(
        f"/api/v1/rooms/{room.id}/slots",
        headers={"Authorization": f"Bearer {employee_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


@pytest.mark.asyncio
async def test_admin_can_deactivate_time_slot(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    _, token = await admin_factory()
    room = await room_factory()

    create_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    slot_id = create_response.json()["id"]

    delete_response = await client.delete(
        f"/api/v1/rooms/{room.id}/slots/{slot_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert delete_response.status_code == 204

    get_response = await client.get(
        f"/api/v1/rooms/{room.id}/slots/{slot_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert get_response.status_code == 200
    assert get_response.json()["is_active"] is False


@pytest.mark.asyncio
async def test_partial_update_with_invalid_range_returns_422(
    client: AsyncClient,
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_factory: Callable[..., Awaitable[Room]],
) -> None:
    _, token = await admin_factory()
    room = await room_factory()

    create_response = await client.post(
        f"/api/v1/rooms/{room.id}/slots",
        json={"start_time": "09:00", "end_time": "11:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    slot_id = create_response.json()["id"]

    update_response = await client.patch(
        f"/api/v1/rooms/{room.id}/slots/{slot_id}",
        json={"start_time": "12:00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert update_response.status_code == 422

    assert update_response.json() == {
        "detail": ("Время окончания должно быть позже времени начала")
    }
