from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.db import Base, get_db
from app.core.redis import get_redis
from app.main import create_app

# Registers ChartCache (and every future domain model) on Base.metadata —
# a model only exists to SQLAlchemy once its module has been imported.
from app.services.chart_calc.models import ChartCache  # noqa: F401
from app.services.entitlement.models import (  # noqa: F401
    CreditTransaction,
    DayPass,
    OcrRequest,
    PalmAnalysisRequest,
    ReadingRequest,
    Subscription,
    Wallet,
)
from app.services.payments.models import ProcessedWebhookEvent  # noqa: F401
from app.services.profile.models import BirthProfile, User  # noqa: F401


@pytest.fixture
async def client(db_session: AsyncSession, redis_client: Redis) -> AsyncGenerator[AsyncClient, None]:
    """Every HTTP-level test hits the isolated test DB/Redis (never the
    real dev database) via dependency overrides."""
    app = create_app()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_redis] = lambda: redis_client

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def db_session_factory() -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    """Throwaway test DB: creates all tables, yields a sessionmaker bound
    to the test engine, drops everything afterward — each test starts
    from a clean schema. Exposed as a factory (not just a single session)
    so concurrency tests can open multiple independent sessions against
    the same real database, the way separate concurrent requests would.
    """
    test_engine = create_async_engine(get_settings().core.test_database_url)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)
    yield session_factory

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest.fixture
async def db_session(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncSession, None]:
    async with db_session_factory() as session:
        yield session


@pytest.fixture
async def redis_client() -> AsyncGenerator[Redis, None]:
    """Uses a separate Redis DB index from the real dev cache (db 1 vs
    db 0) so tests never collide with or pollute local dev data."""
    client = Redis.from_url(get_settings().core.test_redis_url, decode_responses=True)
    await client.flushdb()
    yield client
    await client.flushdb()
    await client.aclose()
