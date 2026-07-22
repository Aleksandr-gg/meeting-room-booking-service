from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.models import User
from app.services.user import get_user_by_username


async def authenticate_user(
    session: AsyncSession, username: str, password: str
) -> User | None:
    """Проверяет учётные данные пользователя.

    Пользователь считается успешно аутентифицированным, если он
    существует, активен и переданный пароль соответствует хешу,
    сохранённому в базе данных.
    """
    user = await get_user_by_username(session=session, username=username)

    if user is None:
        return None

    if not user.is_active:
        return None

    if not verify_password(
        plain_password=password, hashed_password=user.hashed_password
    ):
        return None

    return user
