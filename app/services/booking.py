from collections.abc import Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking, Room, TimeSlot, User, UserRole
from app.schemas import (
    AvailabilityRead,
    AvailabilitySlotRead,
    BookingCreate,
    RoomAvailabilityRead,
)


class BookingNotFoundError(Exception):
    """Бронирование не найдено."""


class BookingAlreadyExistsError(Exception):
    """Выбранный слот уже забронирован на указанную дату."""


class BookingPermissionDeniedError(Exception):
    """Пользователь не может отменить чужое бронирование."""


class BookingUnavailableError(Exception):
    """Комната или временной слот недоступны."""


class BookingTimeSlotNotFoundError(Exception):
    """Временной слот не найден."""


async def get_booking_by_id(
    session: AsyncSession, booking_id: int
) -> Booking | None:
    """Возвращает бронирование по идентификатору."""
    return await session.get(Booking, booking_id)


async def get_existing_booking(
    session: AsyncSession, time_slot_id: int, booking_date: date
) -> Booking | None:
    """Ищет бронирование слота на указанную дату."""
    query = select(Booking).where(
        Booking.time_slot_id == time_slot_id,
        Booking.booking_date == booking_date,
    )

    result = await session.execute(query)

    return result.scalar_one_or_none()


async def get_user_bookings(
    session: AsyncSession, user_id: int
) -> Sequence[Booking]:
    """Возвращает бронирования выбранного пользователя.

    Результат сортируется по дате бронирования и идентификатору.
    """
    query = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booking_date, Booking.id)
    )

    result = await session.scalars(query)

    return result.all()


async def get_bookings(session: AsyncSession) -> Sequence[Booking]:
    """Возвращает все бронирования системы.

    Результат сортируется по дате бронирования и идентификатору.
    """
    query = select(Booking).order_by(Booking.booking_date, Booking.id)

    result = await session.scalars(query)

    return result.all()


async def create_booking(
    session: AsyncSession, current_user: User, booking_data: BookingCreate
) -> Booking:
    """Создаёт бронирование для текущего пользователя.

    Перед сохранением проверяются существование и активность
    временного слота и комнаты, а также отсутствие другой брони
    этого слота на выбранную дату.
    """
    time_slot = await session.get(TimeSlot, booking_data.time_slot_id)

    if time_slot is None:
        raise BookingTimeSlotNotFoundError

    if not time_slot.is_active:
        raise BookingUnavailableError

    room = await session.get(Room, time_slot.room_id)

    if room is None or not room.is_active:
        raise BookingUnavailableError

    existing_booking = await get_existing_booking(
        session=session,
        time_slot_id=booking_data.time_slot_id,
        booking_date=booking_data.booking_date,
    )

    if existing_booking is not None:
        raise BookingAlreadyExistsError

    booking = Booking(
        user_id=current_user.id,
        time_slot_id=booking_data.time_slot_id,
        booking_date=booking_data.booking_date,
    )

    session.add(booking)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()

        raise BookingAlreadyExistsError from error

    await session.refresh(booking)

    return booking


async def cancel_booking(
    session: AsyncSession, booking_id: int, current_user: User
) -> None:
    """Отменяет бронирование.

    Сотрудник может отменить только собственное бронирование.
    Администратор может отменить бронирование любого пользователя.
    """
    booking = await get_booking_by_id(session=session, booking_id=booking_id)

    if booking is None:
        raise BookingNotFoundError

    is_owner = booking.user_id == current_user.id
    is_admin = current_user.role == UserRole.ADMIN

    if not is_owner and not is_admin:
        raise BookingPermissionDeniedError

    await session.delete(booking)
    await session.commit()


async def get_availability(
    session: AsyncSession, booking_date: date
) -> AvailabilityRead:
    """Формирует расписание доступности комнат на указанную дату.

    В ответ включаются только активные комнаты и активные временные
    слоты. Для каждого слота определяется наличие бронирования
    на выбранную дату.
    """
    rooms_query = (
        select(Room).where(Room.is_active.is_(True)).order_by(Room.id)
    )

    rooms_result = await session.scalars(rooms_query)
    rooms = list(rooms_result.all())

    if not rooms:
        return AvailabilityRead(booking_date=booking_date, rooms=[])

    room_ids = [room.id for room in rooms]

    slots_query = (
        select(TimeSlot)
        .where(TimeSlot.room_id.in_(room_ids), TimeSlot.is_active.is_(True))
        .order_by(TimeSlot.room_id, TimeSlot.start_time, TimeSlot.id)
    )

    slots_result = await session.scalars(slots_query)
    time_slots = list(slots_result.all())

    booked_slot_ids: set[int] = set()

    if time_slots:
        slot_ids = [slot.id for slot in time_slots]

        bookings_query = select(Booking.time_slot_id).where(
            Booking.booking_date == booking_date,
            Booking.time_slot_id.in_(slot_ids),
        )

        booked_slots_result = await session.scalars(bookings_query)

        booked_slot_ids = set(booked_slots_result.all())

    slots_by_room: dict[int, list[AvailabilitySlotRead]] = {
        room.id: [] for room in rooms
    }

    for slot in time_slots:
        slots_by_room[slot.room_id].append(
            AvailabilitySlotRead(
                time_slot_id=slot.id,
                start_time=slot.start_time,
                end_time=slot.end_time,
                is_available=(slot.id not in booked_slot_ids),
            )
        )

    room_availability = [
        RoomAvailabilityRead(
            room_id=room.id,
            room_name=room.name,
            description=room.description,
            slots=slots_by_room[room.id],
        )
        for room in rooms
    ]

    return AvailabilityRead(booking_date=booking_date, rooms=room_availability)
