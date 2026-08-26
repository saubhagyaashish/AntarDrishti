"""Persistent event loop for RQ worker jobs.

The async DB engine (`app.core.db.engine`/`async_session_factory`) and the
async Redis client (`app.core.redis.get_redis`, `@lru_cache`d) are
module-level singletons whose connections bind to the event loop that is
running when they are first used. RQ jobs are sync functions, and the naive
bridge `asyncio.run(coro)` creates *and destroys* a fresh loop per job — so
pooled asyncpg/redis connections created on an earlier job's loop are
"attached to a different loop" on the next job
(`RuntimeError: ... got Future ... attached to a different loop`).

Keeping one loop alive for the worker's lifetime means connections stay
bound to a single loop across jobs. Use `run_coro_sync(coro)` from a job's
sync entrypoint instead of `asyncio.run(coro)`.
"""

import asyncio
from collections.abc import Coroutine
from typing import TypeVar

_T = TypeVar("_T")

_loop: asyncio.AbstractEventLoop | None = None


def run_coro_sync(coro: Coroutine[object, object, _T]) -> _T:
    """Run an async job coroutine on the worker's shared persistent loop."""
    global _loop
    if _loop is None or _loop.is_closed():
        _loop = asyncio.new_event_loop()
    return _loop.run_until_complete(coro)