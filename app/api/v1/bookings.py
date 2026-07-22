from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.dependencies import (
    ActiveUserDependency,
    SessionDependency,
    get_current_admin,
)
from app.schemas import BookingCreate, BookingRead
from app.services import (
    BookingAlreadyExistsError,
    BookingNotFoundError,
    BookingPermissionDeniedError,
    BookingTimeSlotNotFoundError,
    BookingUnavailableError,
    cancel_booking,
    create_booking,
    get_bookings,
    get_user_bookings,
)

router = APIRouter(prefix="/bookings")


@router.post(
    "",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание бронирования",
    description=("Бронирует временной слот для текущего пользователя."),
)
async def create_new_booking(
    booking_data: BookingCreate,
    session: SessionDependency,
    current_user: ActiveUserDependency,
) -> BookingRead:
    try:
        booking = await create_booking(
            session=session,
            current_user=current_user,
            booking_data=booking_data,
        )
    except BookingTimeSlotNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Временной слот не найден",
        ) from error
    except BookingUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=("Комната или временной слот недоступны для бронирования"),
        ) from error
    except BookingAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=("Выбранный слот уже забронирован на указанную дату"),
        ) from error

    return BookingRead.model_validate(booking)


@router.get(
    "/me",
    response_model=list[BookingRead],
    summary="Мои бронирования",
    description=("Возвращает бронирования текущего пользователя."),
)
async def read_my_bookings(
    session: SessionDependency, current_user: ActiveUserDependency
) -> list[BookingRead]:
    bookings = await get_user_bookings(
        session=session, user_id=current_user.id
    )

    return [BookingRead.model_validate(booking) for booking in bookings]


@router.get(
    "",
    response_model=list[BookingRead],
    dependencies=[Depends(get_current_admin)],
    summary="Все бронирования",
    description=("Возвращает все бронирования. Доступно администратору."),
)
async def read_all_bookings(session: SessionDependency) -> list[BookingRead]:
    bookings = await get_bookings(session=session)

    return [BookingRead.model_validate(booking) for booking in bookings]


@router.delete(
    "/{booking_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Отмена бронирования",
    description=(
        "Сотрудник отменяет своё бронирование, администратор — любое."
    ),
)
async def delete_booking(
    booking_id: int,
    session: SessionDependency,
    current_user: ActiveUserDependency,
) -> Response:
    try:
        await cancel_booking(
            session=session, booking_id=booking_id, current_user=current_user
        )
    except BookingNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Бронирование не найдено",
        ) from error
    except BookingPermissionDeniedError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=("Нельзя отменить чужое бронирование"),
        ) from error

    return Response(status_code=status.HTTP_204_NO_CONTENT)
