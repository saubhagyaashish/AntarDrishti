import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import get_settings
from app.core.db import Base, engine

# Every domain's SQLAlchemy models must be imported here so Alembic's
# autogeneration sees them via Base.metadata — importing app.core.db
# alone isn't enough, models only register on import.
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

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = get_settings().core.database_url
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable: AsyncEngine = engine
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
