from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.user import UserRole


class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50, examples=["alexander"])

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        normalized_username = value.strip()

        if any(character.isspace() for character in normalized_username):
            raise ValueError("Логин не должен содержать пробелы")

        return normalized_username


class UserCreate(UserBase):
    password: str = Field(
        min_length=8, max_length=128, examples=["strong_password_123"]
    )


class UserRead(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
