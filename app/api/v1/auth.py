from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.dependencies import SessionDependency
from app.core.security import create_access_token
from app.schemas import Token
from app.services import authenticate_user

router = APIRouter(prefix="/auth")

OAuth2FormDependency = Annotated[OAuth2PasswordRequestForm, Depends()]


@router.post(
    "/token",
    response_model=Token,
    summary="Получение JWT-токена",
    description="Проверяет логин и пароль и возвращает access-токен.",
)
async def login_for_access_token(
    form_data: OAuth2FormDependency, session: SessionDependency
) -> Token:
    user = await authenticate_user(
        session=session,
        username=form_data.username,
        password=form_data.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.username)

    return Token(access_token=access_token)
