from datetime import datetime
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class RoomBase(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Орион"])

    description: str | None = Field(
        default=None,
        max_length=1000,
        examples=["Переговорная на 8 человек с проектором"],
    )

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized_name = value.strip()

        if not normalized_name:
            raise ValueError("Название комнаты не должно быть пустым")

        return normalized_name

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized_description = value.strip()

        return normalized_description or None


class RoomCreate(RoomBase):
    pass


class RoomUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)

    description: str | None = Field(default=None, max_length=1000)

    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized_name = value.strip()

        if not normalized_name:
            raise ValueError("Название комнаты не должно быть пустым")

        return normalized_name

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized_description = value.strip()

        return normalized_description or None

    @model_validator(mode="after")
    def validate_nullable_fields(self) -> Self:
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Название комнаты не может быть null")

        if "is_active" in self.model_fields_set and self.is_active is None:
            raise ValueError("Статус активности не может быть null")

        return self


class RoomRead(RoomBase):
    id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
