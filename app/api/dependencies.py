from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import TokenValidationError, decode_access_token
from app.db.session import get_async_session
from app.models import User, UserRole
from app.services.user import get_user_by_username

settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_v1_prefix}/auth/token"
)

SessionDependency = Annotated[AsyncSession, Depends(get_async_session)]

TokenDependency = Annotated[str, Depends(oauth2_scheme)]


async def get_current_user(
    token: TokenDependency, session: SessionDependency
) -> User:
    """Возвращает пользователя из действующего JWT-токена.

    Токен декодируется, после чего пользователь загружается из базы
    по логину, записанному в claim sub.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось проверить учётные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        username = decode_access_token(token)
    except TokenValidationError as error:
        raise credentials_exception from error

    user = await get_user_by_username(session=session, username=username)

    if user is None:
        raise credentials_exception

    return user


CurrentUserDependency = Annotated[User, Depends(get_current_user)]


async def get_current_active_user(current_user: CurrentUserDependency) -> User:
    """Проверяет активность текущего пользователя."""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь деактивирован",
        )

    return current_user


ActiveUserDependency = Annotated[User, Depends(get_current_active_user)]


async def get_current_admin(current_user: ActiveUserDependency) -> User:
    """Проверяет административные права пользователя."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Недостаточно прав"
        )

    return current_user


AdminDependency = Annotated[User, Depends(get_current_admin)]
