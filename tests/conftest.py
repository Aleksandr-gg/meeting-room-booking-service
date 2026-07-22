from collections.abc import AsyncGenerator, Awaitable, Callable
from datetime import date, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_async_session
from app.main import app
from app.models import Room, TimeSlot, User, UserRole
from app.schemas import RoomCreate, TimeSlotCreate, UserCreate
from app.services import create_room, create_time_slot, create_user


@pytest_asyncio.fixture
async def test_session_factory() -> AsyncGenerator[
    async_sessionmaker[AsyncSession], None
]:
    test_engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    session_factory = async_sessionmaker(
        bind=test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield session_factory

    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)

    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session(
    test_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(
    test_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_async_session() -> AsyncGenerator[
        AsyncSession, None
    ]:
        async with test_session_factory() as session:
            yield session

    app.dependency_overrides[get_async_session] = override_get_async_session

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as async_client:
        yield async_client

    app.dependency_overrides.clear()


@pytest.fixture
def access_token_factory(
    client: AsyncClient,
) -> Callable[[str, str], Awaitable[str]]:
    async def get_access_token(username: str, password: str) -> str:
        response = await client.post(
            "/api/v1/auth/token",
            data={"username": username, "password": password},
        )

        assert response.status_code == 200

        return response.json()["access_token"]

    return get_access_token


@pytest.fixture
def future_date_factory() -> Callable[..., date]:
    def get_future_date(days: int = 1) -> date:
        return date.today() + timedelta(days=days)

    return get_future_date


@pytest.fixture
def user_factory(db_session: AsyncSession) -> Callable[..., Awaitable[User]]:
    async def create_test_user(
        username: str = "employee",
        password: str = "strong_employee_password_123",
        role: UserRole = UserRole.EMPLOYEE,
    ) -> User:
        return await create_user(
            session=db_session,
            user_data=UserCreate(username=username, password=password),
            role=role,
        )

    return create_test_user


@pytest.fixture
def employee_factory(
    user_factory: Callable[..., Awaitable[User]],
    access_token_factory: Callable[[str, str], Awaitable[str]],
) -> Callable[..., Awaitable[tuple[User, str]]]:
    async def create_employee(
        username: str = "employee",
        password: str = "strong_employee_password_123",
    ) -> tuple[User, str]:
        user = await user_factory(username=username, password=password)

        token = await access_token_factory(username, password)

        return user, token

    return create_employee


@pytest.fixture
def admin_factory(
    user_factory: Callable[..., Awaitable[User]],
    access_token_factory: Callable[[str, str], Awaitable[str]],
) -> Callable[..., Awaitable[tuple[User, str]]]:
    async def create_admin(
        username: str = "admin", password: str = "strong_admin_password_123"
    ) -> tuple[User, str]:
        admin = await user_factory(
            username=username, password=password, role=UserRole.ADMIN
        )

        token = await access_token_factory(username, password)

        return admin, token

    return create_admin


@pytest.fixture
def room_factory(db_session: AsyncSession) -> Callable[..., Awaitable[Room]]:
    async def create_test_room(
        name: str = "Орион", description: str | None = "Комната с проектором"
    ) -> Room:
        return await create_room(
            session=db_session,
            room_data=RoomCreate(name=name, description=description),
        )

    return create_test_room


@pytest.fixture
def room_with_slot_factory(
    db_session: AsyncSession, room_factory: Callable[..., Awaitable[Room]]
) -> Callable[..., Awaitable[tuple[Room, TimeSlot]]]:
    async def create_room_with_slot(
        room_name: str = "Орион",
        description: str | None = "Комната с проектором",
        start_time: str = "09:00",
        end_time: str = "11:00",
    ) -> tuple[Room, TimeSlot]:
        room = await room_factory(name=room_name, description=description)

        time_slot = await create_time_slot(
            session=db_session,
            room_id=room.id,
            slot_data=TimeSlotCreate(start_time=start_time, end_time=end_time),
        )

        return room, time_slot

    return create_room_with_slot
