"""Redis-only cache for teaser content — deliberately not a
Postgres-backed read-through cache like `chart_calc/cache.py`'s
`ChartCacheStore`. Chart results are expensive to compute and valid
forever, so they're worth permanent storage; teaser content is cheap to
regenerate and only ever valid for one UTC day, so a plain Redis key
with the date baked in is enough — no migration, no table, and nothing
lost worth keeping if Redis is ever flushed (it just regenerates on the
next request).
"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from redis.asyncio import Redis

from app.core.logging import get_logger
from app.services.reading_generation.topics import ReadingTopic

_REDIS_KEY_PREFIX = "teaser:"
_log = get_logger(__name__)

# Generous upper bound for one LLM call to complete, so a lock never
# outlives a slow-but-successful generation.
_LOCK_TTL_SECONDS = 30
_POLL_INTERVAL_SECONDS = 0.1
_MAX_POLL_ATTEMPTS = 100  # ~10s max wait for a concurrent winner


def _cache_key(sign: int, topic: ReadingTopic) -> str:
    utc_date = datetime.now(timezone.utc).date().isoformat()
    return f"{_REDIS_KEY_PREFIX}{sign}:{topic.value}:{utc_date}"


class TeaserCacheStore:
    def __init__(self, redis: Redis, cache_ttl_hours: int):
        self._redis = redis
        self._ttl_seconds = cache_ttl_hours * 3600

    async def get_or_generate(self, sign: int, topic: ReadingTopic, generate: Callable[[], Awaitable[str]]) -> str:
        key = _cache_key(sign, topic)

        cached = await self._redis.get(key)
        if cached is not None:
            _log.info("teaser_cache_hit", sign=sign, topic=topic.value)
            return cached

        _log.info("teaser_cache_miss", sign=sign, topic=topic.value)

        # A lock on a *separate* key (not the content key itself) claims
        # the right to generate — this is what actually prevents a burst
        # of concurrent first-requests-of-the-day from each paying for
        # their own LLM call; a plain `SET content NX` (the first version
        # of this method) only deduped the cache *write*, not the call.
        lock_key = f"{key}:lock"
        acquired = await self._redis.set(lock_key, "1", ex=_LOCK_TTL_SECONDS, nx=True)
        if not acquired:
            for _ in range(_MAX_POLL_ATTEMPTS):
                await asyncio.sleep(_POLL_INTERVAL_SECONDS)
                cached = await self._redis.get(key)
                if cached is not None:
                    _log.info("teaser_cache_hit", sign=sign, topic=topic.value, source="waited_for_concurrent_generation")
                    return cached
            # The lock holder never finished (crashed?) — fall back to
            # generating ourselves rather than waiting forever.
            _log.warning("teaser_lock_wait_timed_out", sign=sign, topic=topic.value)

        start = time.perf_counter()
        content = await generate()
        duration_ms = (time.perf_counter() - start) * 1000
        _log.info("teaser_generated", sign=sign, topic=topic.value, duration_ms=round(duration_ms, 2))

        await self._redis.set(key, content, ex=self._ttl_seconds)
        return content
