from collections.abc import Sequence
from datetime import time

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TimeSlot
from app.schemas import TimeSlotCreate, TimeSlotUpdate
from app.services.room import RoomNotFoundError, get_room_by_id


class TimeSlotNotFoundError(Exception):
    """Временной слот не найден."""


class TimeSlotOverlapError(Exception):
    """Временной слот пересекается с существующим."""


class InvalidTimeSlotRangeError(Exception):
    """Время окончания должно быть позже времени начала."""


async def get_time_slot_by_id(
    session: AsyncSession, room_id: int, slot_id: int
) -> TimeSlot | None:
    """Возвращает временной слот выбранной комнаты.

    Одновременно проверяется идентификатор слота и принадлежность
    слота указанной комнате.
    """
    query = select(TimeSlot).where(
        TimeSlot.id == slot_id, TimeSlot.room_id == room_id
    )

    result = await session.execute(query)

    return result.scalar_one_or_none()


async def get_time_slots_by_room(
    session: AsyncSession, room_id: int
) -> Sequence[TimeSlot]:
    """Возвращает временные слоты выбранной комнаты.

    Слоты сортируются по времени начала, а затем по идентификатору.
    """
    query = (
        select(TimeSlot)
        .where(TimeSlot.room_id == room_id)
        .order_by(TimeSlot.start_time, TimeSlot.id)
    )

    result = await session.scalars(query)

    return result.all()


async def get_overlapping_time_slot(
    session: AsyncSession,
    room_id: int,
    start_time: time,
    end_time: time,
    exclude_slot_id: int | None = None,
) -> TimeSlot | None:
    """Ищет активный слот, пересекающийся с заданным интервалом.

    Соседние интервалы, у которых окончание одного совпадает
    с началом другого, пересечением не считаются.
    """
    query = select(TimeSlot).where(
        TimeSlot.room_id == room_id,
        TimeSlot.is_active.is_(True),
        TimeSlot.start_time < end_time,
        TimeSlot.end_time > start_time,
    )

    if exclude_slot_id is not None:
        query = query.where(TimeSlot.id != exclude_slot_id)

    result = await session.execute(query)

    return result.scalars().first()


async def create_time_slot(
    session: AsyncSession, room_id: int, slot_data: TimeSlotCreate
) -> TimeSlot:
    """Создаёт временной слот для переговорной комнаты.

    Перед сохранением проверяется существование комнаты и отсутствие
    пересечений с другими активными слотами этой комнаты.
    """
    room = await get_room_by_id(session=session, room_id=room_id)

    if room is None:
        raise RoomNotFoundError

    overlapping_slot = await get_overlapping_time_slot(
        session=session,
        room_id=room_id,
        start_time=slot_data.start_time,
        end_time=slot_data.end_time,
    )

    if overlapping_slot is not None:
        raise TimeSlotOverlapError

    slot = TimeSlot(
        room_id=room_id,
        start_time=slot_data.start_time,
        end_time=slot_data.end_time,
        is_active=True,
    )

    session.add(slot)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()

        raise TimeSlotOverlapError from error

    await session.refresh(slot)

    return slot


async def update_time_slot(
    session: AsyncSession,
    room_id: int,
    slot_id: int,
    slot_data: TimeSlotUpdate,
) -> TimeSlot:
    """Частично изменяет временной слот.

    Итоговый интервал проверяется даже тогда, когда клиент передал
    только время начала или только время окончания.
    """
    slot = await get_time_slot_by_id(
        session=session, room_id=room_id, slot_id=slot_id
    )

    if slot is None:
        raise TimeSlotNotFoundError

    update_data = slot_data.model_dump(exclude_unset=True)

    new_start_time = update_data.get("start_time", slot.start_time)
    new_end_time = update_data.get("end_time", slot.end_time)
    new_is_active = update_data.get("is_active", slot.is_active)

    if new_end_time <= new_start_time:
        raise InvalidTimeSlotRangeError

    if new_is_active:
        overlapping_slot = await get_overlapping_time_slot(
            session=session,
            room_id=room_id,
            start_time=new_start_time,
            end_time=new_end_time,
            exclude_slot_id=slot.id,
        )

        if overlapping_slot is not None:
            raise TimeSlotOverlapError

    for field_name, value in update_data.items():
        setattr(slot, field_name, value)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()

        raise TimeSlotOverlapError from error

    await session.refresh(slot)

    return slot


async def deactivate_time_slot(
    session: AsyncSession, room_id: int, slot_id: int
) -> None:
    """Деактивирует временной слот.

    Запись сохраняется в базе данных, но перестаёт участвовать
    в расписании и проверке пересечений активных слотов.
    """
    slot = await get_time_slot_by_id(
        session=session, room_id=room_id, slot_id=slot_id
    )

    if slot is None:
        raise TimeSlotNotFoundError

    slot.is_active = False

    await session.commit()
