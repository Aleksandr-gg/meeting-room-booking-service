from fastapi import APIRouter, HTTPException, Response, status

from app.api.dependencies import (
    ActiveUserDependency,
    AdminDependency,
    SessionDependency,
)
from app.schemas import TimeSlotCreate, TimeSlotRead, TimeSlotUpdate
from app.services import (
    InvalidTimeSlotRangeError,
    RoomNotFoundError,
    TimeSlotNotFoundError,
    TimeSlotOverlapError,
    create_time_slot,
    deactivate_time_slot,
    get_room_by_id,
    get_time_slot_by_id,
    get_time_slots_by_room,
    update_time_slot,
)

router = APIRouter(prefix="/rooms/{room_id}/slots")


@router.get(
    "",
    response_model=list[TimeSlotRead],
    summary="Список временных слотов",
    description="Возвращает слоты выбранной переговорной комнаты.",
)
async def read_time_slots(
    room_id: int,
    session: SessionDependency,
    current_user: ActiveUserDependency,
) -> list[TimeSlotRead]:
    room = await get_room_by_id(session=session, room_id=room_id)

    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Переговорная комната не найдена",
        )

    slots = await get_time_slots_by_room(session=session, room_id=room_id)

    return [TimeSlotRead.model_validate(slot) for slot in slots]


@router.get(
    "/{slot_id}",
    response_model=TimeSlotRead,
    summary="Получение временного слота",
    description="Возвращает временной слот по идентификатору.",
)
async def read_time_slot(
    room_id: int,
    slot_id: int,
    session: SessionDependency,
    current_user: ActiveUserDependency,
) -> TimeSlotRead:
    slot = await get_time_slot_by_id(
        session=session, room_id=room_id, slot_id=slot_id
    )

    if slot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Временной слот не найден",
        )

    return TimeSlotRead.model_validate(slot)


@router.post(
    "",
    response_model=TimeSlotRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание временного слота",
    description="Создаёт слот комнаты. Доступно администратору.",
)
async def create_new_time_slot(
    room_id: int,
    slot_data: TimeSlotCreate,
    session: SessionDependency,
    current_admin: AdminDependency,
) -> TimeSlotRead:
    try:
        slot = await create_time_slot(
            session=session, room_id=room_id, slot_data=slot_data
        )
    except RoomNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Переговорная комната не найдена",
        ) from error
    except TimeSlotOverlapError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Временной слот пересекается с существующим активным слотом"
            ),
        ) from error

    return TimeSlotRead.model_validate(slot)


@router.patch(
    "/{slot_id}",
    response_model=TimeSlotRead,
    summary="Изменение временного слота",
    description="Изменяет слот комнаты. Доступно администратору.",
)
async def update_existing_time_slot(
    room_id: int,
    slot_id: int,
    slot_data: TimeSlotUpdate,
    session: SessionDependency,
    current_admin: AdminDependency,
) -> TimeSlotRead:
    try:
        slot = await update_time_slot(
            session=session,
            room_id=room_id,
            slot_id=slot_id,
            slot_data=slot_data,
        )
    except TimeSlotNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Временной слот не найден",
        ) from error
    except InvalidTimeSlotRangeError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=("Время окончания должно быть позже времени начала"),
        ) from error
    except TimeSlotOverlapError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Временной слот пересекается с существующим активным слотом"
            ),
        ) from error

    return TimeSlotRead.model_validate(slot)


@router.delete(
    "/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Деактивация временного слота",
    description="Деактивирует слот. Доступно администратору.",
)
async def delete_existing_time_slot(
    room_id: int,
    slot_id: int,
    session: SessionDependency,
    current_admin: AdminDependency,
) -> Response:
    try:
        await deactivate_time_slot(
            session=session, room_id=room_id, slot_id=slot_id
        )
    except TimeSlotNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Временной слот не найден",
        ) from error

    return Response(status_code=status.HTTP_204_NO_CONTENT)
