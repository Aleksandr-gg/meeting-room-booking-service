from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BookingCreate(BaseModel):
    time_slot_id: int = Field(gt=0, examples=[1])

    booking_date: date = Field(examples=["2026-07-25"])

    @field_validator("booking_date")
    @classmethod
    def validate_booking_date(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("Нельзя забронировать слот на прошедшую дату")

        return value


class BookingRead(BaseModel):
    id: int
    user_id: int
    time_slot_id: int
    booking_date: date
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
