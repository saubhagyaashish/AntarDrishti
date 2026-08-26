"""Redis read-through cache in front of Postgres for chart results.
Compute once, cache forever (PROJECT.md principle 4) — the cache key
hashes every input that affects the output, so it's safe to never
expire or invalidate.
"""

import hashlib
import time
from collections.abc import Callable
from datetime import datetime

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.services.chart_calc.models import ChartCache
from app.services.chart_calc.schemas import ChartResult

_REDIS_KEY_PREFIX = "chart:"
_log = get_logger(__name__)


def compute_cache_key(
    birth_datetime_utc: datetime,
    latitude: float,
    longitude: float,
    ayanamsha_method: str,
    house_system: str,
) -> str:
    raw = f"{birth_datetime_utc.isoformat()}|{latitude:.6f}|{longitude:.6f}|{ayanamsha_method}|{house_system}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ChartCacheStore:
    def __init__(self, db: AsyncSession, redis: Redis):
        self._db = db
        self._redis = redis

    async def get(self, cache_key: str) -> ChartResult | None:
        cached_json = await self._redis.get(_REDIS_KEY_PREFIX + cache_key)
        if cached_json is not None:
            _log.info("chart_cache_hit", source="redis", cache_key=cache_key)
            return ChartResult.model_validate_json(cached_json)

        row = await self._db.get(ChartCache, cache_key)
        if row is None:
            _log.info("chart_cache_miss", cache_key=cache_key)
            return None

        chart = ChartResult.model_validate(row.chart_json)
        await self._redis.set(_REDIS_KEY_PREFIX + cache_key, chart.model_dump_json())
        _log.info("chart_cache_hit", source="postgres", cache_key=cache_key)
        return chart

    async def set(self, cache_key: str, chart: ChartResult) -> None:
        self._db.add(ChartCache(cache_key=cache_key, chart_json=chart.model_dump(mode="json")))
        await self._db.commit()
        await self._redis.set(_REDIS_KEY_PREFIX + cache_key, chart.model_dump_json())

    async def get_or_compute(self, cache_key: str, compute: Callable[[], ChartResult]) -> ChartResult:
        existing = await self.get(cache_key)
        if existing is not None:
            return existing

        start = time.perf_counter()
        chart = compute()
        duration_ms = (time.perf_counter() - start) * 1000
        _log.info("chart_computed", cache_key=cache_key, duration_ms=round(duration_ms, 2))
        # A second concurrent request could race here and insert the same
        # cache_key twice; the primary key makes that a harmless conflict
        # to catch and ignore, since the chart is deterministic anyway.
        try:
            await self.set(cache_key, chart)
        except Exception:
            await self._db.rollback()
            existing = await self.get(cache_key)
            if existing is not None:
                return existing
            raise
        return chart
