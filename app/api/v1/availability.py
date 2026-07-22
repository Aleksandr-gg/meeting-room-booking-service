from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import SessionDependency, get_current_active_user
from app.schemas import AvailabilityRead
from app.services import get_availability

router = APIRouter(prefix="/availability")

BookingDateQuery = Annotated[
    date,
    Query(
        alias="date",
        description=("Дата, на которую нужно проверить доступность комнат."),
        examples=["2026-07-25"],
    ),
]


@router.get(
    "",
    response_model=AvailabilityRead,
    dependencies=[Depends(get_current_active_user)],
    summary="Доступность переговорных комнат",
    description=(
        "Возвращает активные комнаты и слоты "
        "с их доступностью на выбранную дату."
    ),
)
async def read_availability(
    booking_date: BookingDateQuery, session: SessionDependency
) -> AvailabilityRead:
    return await get_availability(session=session, booking_date=booking_date)
