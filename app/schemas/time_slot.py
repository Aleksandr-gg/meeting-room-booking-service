from datetime import datetime, time
from typing import Self

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class TimeSlotBase(BaseModel):
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_range(self) -> Self:
        if self.end_time <= self.start_time:
            raise ValueError(
                "Время окончания должно быть позже времени начала"
            )

        return self


class TimeSlotCreate(TimeSlotBase):
    pass


class TimeSlotUpdate(BaseModel):
    start_time: time | None = None
    end_time: time | None = None
    is_active: bool | None = None

    @field_validator("start_time", "end_time", "is_active")
    @classmethod
    def reject_null_values(cls, value: time | bool | None) -> time | bool:
        if value is None:
            raise ValueError("Переданное поле не может быть null")

        return value

    @model_validator(mode="after")
    def validate_time_range(self) -> Self:
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time <= self.start_time
        ):
            raise ValueError(
                "Время окончания должно быть позже времени начала"
            )

        return self


class TimeSlotRead(TimeSlotBase):
    id: int
    room_id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
