import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.user import User
from app.models.device import Device
from app.security.passwords import hash_password
from app.security.tokens import create_access_token, generate_device_token, hash_device_token

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session
        await session.rollback()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    user = User(
        email="testuser@example.com",
        password_hash=hash_password("Password123!")
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
def user_token(test_user: User) -> str:
    return create_access_token(user_id=test_user.id, email=test_user.email)


@pytest_asyncio.fixture
async def test_device(db_session: AsyncSession, test_user: User) -> tuple[Device, str]:
    raw_token = generate_device_token()
    token_hash = hash_device_token(raw_token)
    device = Device(
        user_id=test_user.id,
        device_name="Test Phone",
        device_identifier="android_test_123",
        auth_token_hash=token_hash,
        sync_enabled=True
    )
    db_session.add(device)
    await db_session.commit()
    await db_session.refresh(device)
    return device, raw_token


@pytest_asyncio.fixture
async def second_user_and_device(db_session: AsyncSession) -> tuple[User, str, Device, str]:
    from datetime import datetime, timezone
    from app.models.sms import SMSMessage
    user_b = User(
        email="user_b@example.com",
        password_hash=hash_password("Password456!")
    )
    db_session.add(user_b)
    await db_session.commit()
    await db_session.refresh(user_b)

    token_b = create_access_token(user_id=user_b.id, email=user_b.email)

    raw_dev_token_b = generate_device_token()
    device_b = Device(
        user_id=user_b.id,
        device_name="User B Phone",
        device_identifier="hw_user_b_001",
        auth_token_hash=hash_device_token(raw_dev_token_b),
        sync_enabled=True
    )
    db_session.add(device_b)
    await db_session.commit()
    await db_session.refresh(device_b)

    sms_b = SMSMessage(
        device_id=device_b.id,
        external_message_id="msg_b_001",
        sender="+19998887777",
        body="Secret User B message",
        received_at=datetime.now(timezone.utc)
    )
    db_session.add(sms_b)
    await db_session.commit()

    return user_b, token_b, device_b, raw_dev_token_b

