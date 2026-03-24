import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import NullPool, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import get_db
from app.config import settings

TEST_DATABASE_URL = settings.database_url

# Use NullPool to avoid connection sharing issues between async tests
engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
test_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(autouse=True)
async def cleanup_db():
    """Clean up data BEFORE each test. Tables are managed by alembic migrations."""
    async with test_session_factory() as session:
        await session.execute(text("TRUNCATE TABLE outbox_events, payments CASCADE"))
        await session.commit()
    yield


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with test_session_factory() as session:
        yield session


@pytest.fixture
async def client():
    from app.api.app import create_app

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    @asynccontextmanager
    async def mock_lifespan(app):
        yield

    app.router.lifespan_context = mock_lifespan

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def api_headers():
    return {"X-API-Key": settings.api_key}


@pytest.fixture
def payment_body():
    return {
        "amount": "100.50",
        "currency": "RUB",
        "description": "Test payment",
        "metadata": {"order_id": "123"},
        "webhook_url": "https://example.com/webhook",
    }


@pytest.fixture
def idempotency_key():
    return str(uuid.uuid4())
