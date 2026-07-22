from collections.abc import Awaitable, Callable
from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Room, TimeSlot, User
from app.schemas import BookingCreate
from app.services import create_booking


@pytest.mark.asyncio
async def test_employee_cannot_get_all_bookings(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await employee_factory()

    response = await client.get(
        "/api/v1/bookings", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403

    assert response.json() == {"detail": "Недостаточно прав"}


@pytest.mark.asyncio
async def test_admin_can_get_all_bookings(
    client: AsyncClient,
    db_session: AsyncSession,
    user_factory: Callable[..., Awaitable[User]],
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    first_user = await user_factory(
        username="first_employee", password="strong_first_password_123"
    )

    second_user = await user_factory(
        username="second_employee", password="strong_second_password_123"
    )

    _, admin_token = await admin_factory()

    _, first_slot = await room_with_slot_factory(
        room_name="Орион", start_time="09:00", end_time="11:00"
    )

    _, second_slot = await room_with_slot_factory(
        room_name="Марс", start_time="13:00", end_time="15:00"
    )

    first_booking = await create_booking(
        session=db_session,
        current_user=first_user,
        booking_data=BookingCreate(
            time_slot_id=first_slot.id, booking_date=future_date_factory(1)
        ),
    )

    second_booking = await create_booking(
        session=db_session,
        current_user=second_user,
        booking_data=BookingCreate(
            time_slot_id=second_slot.id, booking_date=future_date_factory(2)
        ),
    )

    response = await client.get(
        "/api/v1/bookings", headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200

    response_data = response.json()

    assert len(response_data) == 2

    booking_ids = {booking["id"] for booking in response_data}

    assert booking_ids == {first_booking.id, second_booking.id}

    user_ids = {booking["user_id"] for booking in response_data}

    assert user_ids == {first_user.id, second_user.id}


@pytest.mark.asyncio
async def test_inactive_user_cannot_login(
    client: AsyncClient,
    db_session: AsyncSession,
    user_factory: Callable[..., Awaitable[User]],
) -> None:
    user = await user_factory(
        username="inactive_user", password="strong_inactive_password_123"
    )

    user.is_active = False
    await db_session.commit()

    response = await client.post(
        "/api/v1/auth/token",
        data={
            "username": "inactive_user",
            "password": "strong_inactive_password_123",
        },
    )

    assert response.status_code == 401

    assert response.json() == {"detail": "Неверный логин или пароль"}

    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_existing_token_does_not_allow_inactive_user(
    client: AsyncClient,
    db_session: AsyncSession,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    user, token = await employee_factory()

    user.is_active = False
    await db_session.commit()

    response = await client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403

    assert response.json() == {"detail": "Пользователь деактивирован"}


@pytest.mark.asyncio
async def test_inactive_user_cannot_create_booking(
    client: AsyncClient,
    db_session: AsyncSession,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    user, token = await employee_factory()
    _, time_slot = await room_with_slot_factory()

    user.is_active = False
    await db_session.commit()

    response = await client.post(
        "/api/v1/bookings",
        json={
            "time_slot_id": time_slot.id,
            "booking_date": future_date_factory().isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403

    assert response.json() == {"detail": "Пользователь деактивирован"}


@pytest.mark.asyncio
async def test_delete_unknown_booking_returns_404(
    client: AsyncClient,
    employee_factory: Callable[..., Awaitable[tuple[User, str]]],
) -> None:
    _, token = await employee_factory()

    response = await client.delete(
        "/api/v1/bookings/999999", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404

    assert response.json() == {"detail": "Бронирование не найдено"}


@pytest.mark.asyncio
async def test_admin_can_cancel_another_users_booking(
    client: AsyncClient,
    db_session: AsyncSession,
    user_factory: Callable[..., Awaitable[User]],
    admin_factory: Callable[..., Awaitable[tuple[User, str]]],
    room_with_slot_factory: Callable[..., Awaitable[tuple[Room, TimeSlot]]],
    future_date_factory: Callable[..., date],
) -> None:
    employee = await user_factory()

    _, admin_token = await admin_factory()

    _, time_slot = await room_with_slot_factory()

    booking = await create_booking(
        session=db_session,
        current_user=employee,
        booking_data=BookingCreate(
            time_slot_id=time_slot.id, booking_date=future_date_factory()
        ),
    )

    response = await client.delete(
        f"/api/v1/bookings/{booking.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 204
    assert response.content == b""

    second_response = await client.delete(
        f"/api/v1/bookings/{booking.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert second_response.status_code == 404
