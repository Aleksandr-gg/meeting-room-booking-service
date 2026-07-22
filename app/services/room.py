from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Room
from app.schemas import RoomCreate, RoomUpdate


class RoomNotFoundError(Exception):
    """Переговорная комната не найдена."""


class RoomAlreadyExistsError(Exception):
    """Переговорная комната с таким названием уже существует."""


async def get_room_by_id(session: AsyncSession, room_id: int) -> Room | None:
    """Возвращает переговорную комнату по идентификатору."""
    return await session.get(Room, room_id)


async def get_room_by_name(session: AsyncSession, name: str) -> Room | None:
    """Возвращает переговорную комнату по названию."""
    query = select(Room).where(Room.name == name)

    result = await session.execute(query)

    return result.scalar_one_or_none()


async def get_rooms(session: AsyncSession) -> Sequence[Room]:
    """Возвращает все переговорные комнаты.

    Комнаты сортируются по идентификатору в порядке возрастания.
    """
    query = select(Room).order_by(Room.id)

    result = await session.scalars(query)

    return result.all()


async def create_room(session: AsyncSession, room_data: RoomCreate) -> Room:
    """Создаёт переговорную комнату.

    Новая комната создаётся активной. Название комнаты должно быть
    уникальным.
    """
    existing_room = await get_room_by_name(
        session=session, name=room_data.name
    )

    if existing_room is not None:
        raise RoomAlreadyExistsError

    room = Room(
        name=room_data.name, description=room_data.description, is_active=True
    )

    session.add(room)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()

        raise RoomAlreadyExistsError from error

    await session.refresh(room)

    return room


async def update_room(
    session: AsyncSession, room_id: int, room_data: RoomUpdate
) -> Room:
    """Частично изменяет переговорную комнату.

    Изменяются только поля, которые были явно переданы клиентом.
    """
    room = await get_room_by_id(session=session, room_id=room_id)

    if room is None:
        raise RoomNotFoundError

    update_data = room_data.model_dump(exclude_unset=True)

    new_name = update_data.get("name")

    if new_name is not None and new_name != room.name:
        existing_room = await get_room_by_name(session=session, name=new_name)

        if existing_room is not None:
            raise RoomAlreadyExistsError

    for field_name, value in update_data.items():
        setattr(room, field_name, value)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()

        raise RoomAlreadyExistsError from error

    await session.refresh(room)

    return room


async def deactivate_room(session: AsyncSession, room_id: int) -> None:
    """Деактивирует переговорную комнату.

    Комната не удаляется физически из базы данных. Поле is_active
    устанавливается в False, чтобы сохранить связанные данные.
    """
    room = await get_room_by_id(session=session, room_id=room_id)

    if room is None:
        raise RoomNotFoundError

    room.is_active = False

    await session.commit()
