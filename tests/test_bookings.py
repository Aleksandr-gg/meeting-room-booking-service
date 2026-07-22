from collections.abc import Awaitable, Callable
from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Room, TimeSlot, User


@pytest.mark.asyncio
async def test_employee_can_create_booking(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    user, token = await employee_factory()
    _, slot = await room_with_slot_factory()

    booking_date = future_date_factory()

    response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": booking_date.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["user_id"] == user.id
    assert response_data["time_slot_id"] == slot.id
    assert response_data["booking_date"] == booking_date.isoformat()


@pytest.mark.asyncio
async def test_duplicate_booking_returns_409(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, token = await employee_factory()
    _, slot = await room_with_slot_factory()

    booking_data = {
        "time_slot_id": slot.id,
        "booking_date": future_date_factory().isoformat(),
    }

    first_response = await client.post(
        "/api/v1/bookings",
        json=booking_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    second_response = await client.post(
        "/api/v1/bookings",
        json=booking_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": ("Выбранный слот уже забронирован на указанную дату")
    }


@pytest.mark.asyncio
async def test_user_sees_only_own_bookings(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, first_token = await employee_factory(
        username="first_employee", password="strong_first_password_123"
    )

    _, second_token = await employee_factory(
        username="second_employee", password="strong_second_password_123"
    )

    _, slot = await room_with_slot_factory()

    first_booking_date = future_date_factory(1)
    second_booking_date = future_date_factory(2)

    first_booking_response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": first_booking_date.isoformat(),
        },
        headers={"Authorization": f"Bearer {first_token}"},
    )

    second_booking_response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": second_booking_date.isoformat(),
        },
        headers={"Authorization": f"Bearer {second_token}"},
    )

    assert first_booking_response.status_code == 201
    assert second_booking_response.status_code == 201

    response = await client.get(
        "/api/v1/bookings/me",
        headers={"Authorization": f"Bearer {first_token}"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["booking_date"] == (
        first_booking_date.isoformat()
    )


@pytest.mark.asyncio
async def test_employee_cannot_cancel_another_booking(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, owner_token = await employee_factory(
        username="owner", password="strong_owner_password_123"
    )

    _, another_token = await employee_factory(
        username="another_employee", password="strong_another_password_123"
    )

    _, slot = await room_with_slot_factory()

    booking_response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": future_date_factory().isoformat(),
        },
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    booking_id = booking_response.json()["id"]

    delete_response = await client.delete(
        f"/api/v1/bookings/{booking_id}",
        headers={"Authorization": f"Bearer {another_token}"},
    )

    assert delete_response.status_code == 403

    assert delete_response.json() == {
        "detail": "Нельзя отменить чужое бронирование"
    }


@pytest.mark.asyncio
async def test_owner_can_cancel_and_rebook(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, token = await employee_factory()
    _, slot = await room_with_slot_factory()

    booking_data = {
        "time_slot_id": slot.id,
        "booking_date": future_date_factory().isoformat(),
    }

    booking_response = await client.post(
        "/api/v1/bookings",
        json=booking_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    booking_id = booking_response.json()["id"]

    delete_response = await client.delete(
        f"/api/v1/bookings/{booking_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert delete_response.status_code == 204

    second_booking_response = await client.post(
        "/api/v1/bookings",
        json=booking_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert second_booking_response.status_code == 201


@pytest.mark.asyncio
async def test_admin_can_cancel_any_booking(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, employee_token = await employee_factory()
    _, admin_token = await admin_factory()
    _, slot = await room_with_slot_factory()

    booking_response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": future_date_factory().isoformat(),
        },
        headers={"Authorization": f"Bearer {employee_token}"},
    )

    booking_id = booking_response.json()["id"]

    delete_response = await client.delete(
        f"/api/v1/bookings/{booking_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert delete_response.status_code == 204


@pytest.mark.asyncio
async def test_availability_changes_after_booking(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, token = await employee_factory()
    room, slot = await room_with_slot_factory()

    booking_date = future_date_factory()

    before_response = await client.get(
        "/api/v1/availability",
        params={"date": booking_date.isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert before_response.status_code == 200

    before_slot = before_response.json()["rooms"][0]["slots"][0]

    assert before_slot["time_slot_id"] == slot.id
    assert before_slot["is_available"] is True

    booking_response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": booking_date.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert booking_response.status_code == 201

    after_response = await client.get(
        "/api/v1/availability",
        params={"date": booking_date.isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert after_response.status_code == 200

    response_data = after_response.json()

    assert response_data["booking_date"] == booking_date.isoformat()
    assert response_data["rooms"][0]["room_id"] == room.id

    assert response_data["rooms"][0]["slots"][0]["is_available"] is False


@pytest.mark.asyncio
async def test_inactive_slot_cannot_be_booked(
    client: AsyncClient,
    db_session: AsyncSession,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, token = await employee_factory()
    _, slot = await room_with_slot_factory()

    slot.is_active = False
    await db_session.commit()

    response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": slot.id,
            "booking_date": future_date_factory().isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": ("Комната или временной слот недоступны для бронирования")
    }


@pytest.mark.asyncio
async def test_availability_without_token_returns_401(
    client: AsyncClient, future_date_factory: Callable[..., date]
) -> None:
    response = await client.get(
        "/api/v1/availability",
        params={"date": future_date_factory().isoformat()},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_booking_past_date_returns_422(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    _, token = await employee_factory()
    _, slot = await room_with_slot_factory()

    yesterday = future_date_factory(-1)

    response = await client.post(
        "/api/v1/bookings",
        json={"time_slot_id": slot.id, "booking_date": yesterday.isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
