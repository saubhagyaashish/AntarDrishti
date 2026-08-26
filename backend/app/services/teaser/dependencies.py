from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.core.config import Settings, get_settings
from app.core.redis import get_redis
from app.services.teaser.cache import TeaserCacheStore
from app.services.teaser.service import TeaserService


def get_teaser_service(
    settings: Annotated[Settings, Depends(get_settings)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> TeaserService:
    cache = TeaserCacheStore(redis, settings.teaser.cache_ttl_hours)
    return TeaserService(settings, cache)
