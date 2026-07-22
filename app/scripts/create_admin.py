import argparse
import asyncio

from pydantic import ValidationError

from app.db.session import async_session_factory, engine
from app.models import UserRole
from app.schemas import UserCreate
from app.services import UserAlreadyExistsError, create_user


def parse_arguments() -> argparse.Namespace:
    """Разбирает аргументы командной строки.

    Returns:
        Аргументы с логином и паролем администратора.
    """
    parser = argparse.ArgumentParser(
        description="Создание администратора приложения."
    )

    parser.add_argument(
        "--username", required=True, help="Логин администратора."
    )

    parser.add_argument(
        "--password", required=True, help="Пароль администратора."
    )

    return parser.parse_args()


async def create_admin(username: str, password: str) -> int:
    """Создаёт пользователя с ролью администратора.

    Args:
        username: Логин администратора.
        password: Пароль администратора.

    Returns:
        Код завершения: 0 при успехе и 1 при ошибке.
    """
    try:
        user_data = UserCreate(username=username, password=password)
    except ValidationError as error:
        print("Ошибка валидации данных администратора:")
        print(error)

        return 1

    try:
        async with async_session_factory() as session:
            try:
                admin = await create_user(
                    session=session, user_data=user_data, role=UserRole.ADMIN
                )
            except UserAlreadyExistsError:
                print("Пользователь с таким логином уже существует")

                return 1

        print(
            f"Администратор создан: id={admin.id}, username={admin.username}"
        )

        return 0
    finally:
        await engine.dispose()


def main() -> None:
    """Запускает CLI-команду создания администратора."""
    arguments = parse_arguments()

    exit_code = asyncio.run(
        create_admin(username=arguments.username, password=arguments.password)
    )

    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
