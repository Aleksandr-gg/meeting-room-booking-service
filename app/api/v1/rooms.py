from fastapi import APIRouter, HTTPException, Response, status

from app.api.dependencies import (
    ActiveUserDependency,
    AdminDependency,
    SessionDependency,
)
from app.schemas import RoomCreate, RoomRead, RoomUpdate
from app.services import (
    RoomAlreadyExistsError,
    RoomNotFoundError,
    create_room,
    deactivate_room,
    get_room_by_id,
    get_rooms,
    update_room,
)

router = APIRouter(prefix="/rooms")


@router.get(
    "",
    response_model=list[RoomRead],
    summary="Список переговорных комнат",
    description="Возвращает список всех переговорных комнат.",
)
async def read_rooms(
    session: SessionDependency, current_user: ActiveUserDependency
) -> list[RoomRead]:
    rooms = await get_rooms(session=session)

    return [RoomRead.model_validate(room) for room in rooms]


@router.get(
    "/{room_id}",
    response_model=RoomRead,
    summary="Получение переговорной комнаты",
    description="Возвращает переговорную комнату по идентификатору.",
)
async def read_room(
    room_id: int,
    session: SessionDependency,
    current_user: ActiveUserDependency,
) -> RoomRead:
    room = await get_room_by_id(session=session, room_id=room_id)

    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Переговорная комната не найдена",
        )

    return RoomRead.model_validate(room)


@router.post(
    "",
    response_model=RoomRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание переговорной комнаты",
    description="Создаёт переговорную комнату. Доступно администратору.",
)
async def create_new_room(
    room_data: RoomCreate,
    session: SessionDependency,
    current_admin: AdminDependency,
) -> RoomRead:
    try:
        room = await create_room(session=session, room_data=room_data)
    except RoomAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Комната с таким названием уже существует",
        ) from error

    return RoomRead.model_validate(room)


@router.patch(
    "/{room_id}",
    response_model=RoomRead,
    summary="Изменение переговорной комнаты",
    description="Частично изменяет комнату. Доступно администратору.",
)
async def update_existing_room(
    room_id: int,
    room_data: RoomUpdate,
    session: SessionDependency,
    current_admin: AdminDependency,
) -> RoomRead:
    try:
        room = await update_room(
            session=session, room_id=room_id, room_data=room_data
        )
    except RoomNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Переговорная комната не найдена",
        ) from error
    except RoomAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Комната с таким названием уже существует",
        ) from error

    return RoomRead.model_validate(room)


@router.delete(
    "/{room_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Деактивация переговорной комнаты",
    description="Деактивирует комнату. Доступно администратору.",
)
async def delete_existing_room(
    room_id: int, session: SessionDependency, current_admin: AdminDependency
) -> Response:
    try:
        await deactivate_room(session=session, room_id=room_id)
    except RoomNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Переговорная комната не найдена",
        ) from error

    return Response(status_code=status.HTTP_204_NO_CONTENT)
