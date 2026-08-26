"""RQ job queue — the mechanism for running LLM calls off the request
thread (PROJECT.md §4.8). RQ's synchronous `Worker` needs a synchronous
Redis client, deliberately separate from the async one in
`app/core/redis.py` used everywhere else in the app.
"""

from functools import lru_cache

from redis import Redis
from rq import Queue

from app.core.config import get_settings

READINGS_QUEUE = "readings"


@lru_cache
def get_sync_redis() -> Redis:
    return Redis.from_url(get_settings().core.redis_url)


def get_queue(name: str = READINGS_QUEUE) -> Queue:
    return Queue(name, connection=get_sync_redis())
