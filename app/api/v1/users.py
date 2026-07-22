from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import (
    ActiveUserDependency,
    SessionDependency,
    get_current_admin,
)
from app.schemas import UserCreate, UserRead
from app.services import UserAlreadyExistsError, create_user, get_users

router = APIRouter(prefix="/users")


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создание пользователя",
    description="Создаёт нового пользователя с ролью сотрудника.",
)
async def register_user(
    user_data: UserCreate, session: SessionDependency
) -> UserRead:
    try:
        user = await create_user(session=session, user_data=user_data)
    except UserAlreadyExistsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким логином уже существует",
        ) from error

    return UserRead.model_validate(user)


@router.get(
    "/me",
    response_model=UserRead,
    summary="Текущий пользователь",
    description="Возвращает данные авторизованного пользователя.",
)
async def read_current_user(current_user: ActiveUserDependency) -> UserRead:
    return UserRead.model_validate(current_user)


@router.get(
    "",
    response_model=list[UserRead],
    dependencies=[Depends(get_current_admin)],
    summary="Список пользователей",
)
async def read_users(session: SessionDependency) -> list[UserRead]:
    users = await get_users(session=session)

    return [UserRead.model_validate(user) for user in users]
