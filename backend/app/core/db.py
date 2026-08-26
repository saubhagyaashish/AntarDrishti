from collections.abc import AsyncGenerator
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


def utcnow() -> datetime:
    """Shared `default=` callable for every domain's `created_at` column
    — timezone-aware, unlike the deprecated `datetime.utcnow()`."""
    return datetime.now(timezone.utc)

settings = get_settings()

engine = create_async_engine(
    settings.core.database_url,
    echo=settings.core.environment == "development",
)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session
