from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models import User, UserRole
from app.schemas import UserCreate


class UserAlreadyExistsError(Exception):
    """Пользователь с таким логином уже существует."""


async def get_user_by_username(
    session: AsyncSession, username: str
) -> User | None:
    """Возвращает пользователя по логину."""
    query = select(User).where(User.username == username)

    result = await session.execute(query)

    return result.scalar_one_or_none()


async def get_users(session: AsyncSession) -> Sequence[User]:
    """Возвращает всех пользователей системы.

    Пользователи сортируются по идентификатору в порядке возрастания.
    """
    query = select(User).order_by(User.id)

    result = await session.scalars(query)

    return result.all()


async def create_user(
    session: AsyncSession,
    user_data: UserCreate,
    role: UserRole = UserRole.EMPLOYEE,
) -> User:
    """Создаёт нового пользователя.

    Пароль хешируется перед сохранением. По умолчанию новому
    пользователю назначается роль сотрудника.
    """
    existing_user = await get_user_by_username(
        session=session, username=user_data.username
    )

    if existing_user is not None:
        raise UserAlreadyExistsError

    user = User(
        username=user_data.username,
        hashed_password=hash_password(user_data.password),
        role=role,
        is_active=True,
    )

    session.add(user)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()

        raise UserAlreadyExistsError from error

    await session.refresh(user)

    return user
