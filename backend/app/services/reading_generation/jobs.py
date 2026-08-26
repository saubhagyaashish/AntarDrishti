"""The RQ job that actually calls the LLM — runs in `app/worker.py`'s
process, off the request thread (PROJECT.md §4.8).

Scope note on streaming: PROJECT.md's NFR wants reading generation
streamed to the client rather than blocking on full completion. Running
generation in a background worker (this file) is what satisfies the
"off the request thread" half of that — the HTTP response for creating
a reading returns immediately with a `reading_request_id`, before any
LLM call starts. True token-level streaming *to the client* while a
background job is mid-flight would need a further step (a pub/sub
bridge from worker to API process, e.g. via Redis) that isn't built
here — this job accumulates the full streamed response internally and
persists it once complete; `GET /readings/{id}` polls for that result
rather than tailing live tokens. Called out explicitly as a scope
decision, not a silently dropped requirement.
"""

import asyncio
import time
import uuid

from app.core.config import get_settings
from app.core.db import async_session_factory
from app.core.logging import get_logger
from app.core.redis import get_redis
from app.services.chart_calc.cache import ChartCacheStore, compute_cache_key
from app.services.chart_calc.engine import compute_chart
from app.services.entitlement.models import ReadingRequest
from app.services.entitlement.service import EntitlementService
from app.services.llm.factory import get_narrative_client
from app.services.profile.models import BirthProfile
from app.services.reading_generation.prompts import build_narrative_prompt
from app.services.reading_generation.topics import ReadingTopic

_log = get_logger(__name__)


async def _run(reading_request_id: str) -> None:
    settings = get_settings()
    redis = get_redis()

    async with async_session_factory() as db:
        request_uuid = uuid.UUID(reading_request_id)
        reading_request = await db.get(ReadingRequest, request_uuid)
        if reading_request is None:
            return

        entitlement_service = EntitlementService(db, settings)
        try:
            profile = await db.get(BirthProfile, reading_request.birth_profile_id)

            chart_store = ChartCacheStore(db, redis)
            cache_key = compute_cache_key(
                profile.birth_datetime_utc,
                profile.latitude,
                profile.longitude,
                settings.chart.ayanamsha_method,
                settings.chart.house_system,
            )
            chart = await chart_store.get_or_compute(
                cache_key,
                lambda: compute_chart(profile.birth_datetime_utc, profile.latitude, profile.longitude),
            )

            topic = ReadingTopic(reading_request.topic)
            prompt = build_narrative_prompt(topic, reading_request.prompt_version)
            narrative_client = get_narrative_client(settings)

            start = time.perf_counter()
            chunks = [
                chunk
                async for chunk in narrative_client.generate_stream(
                    prompt=prompt,
                    temperature=settings.llm.narrative_temperature,
                    chart_context=chart.model_dump_json(),
                )
            ]
            duration_ms = (time.perf_counter() - start) * 1000

            generated_text = "".join(chunks)
            _log.info(
                "reading_generation_completed",
                reading_request_id=reading_request_id,
                provider=settings.llm.narrative_provider,
                topic=topic.value,
                duration_ms=round(duration_ms, 2),
                generated_chars=len(generated_text),
            )

            reading_request.generated_text = generated_text
            await db.commit()

            await entitlement_service.confirm_success(reading_request.id)
        except Exception:
            _log.warning("reading_generation_failed", reading_request_id=reading_request_id, exc_info=True)
            await entitlement_service.refund_on_failure(reading_request.id)
            raise


def generate_reading_job(reading_request_id: str) -> None:
    """Sync entrypoint — RQ jobs are sync functions; our stack (DB, LLM
    clients) is async, so this is the one place that bridges the two."""
    asyncio.run(_run(reading_request_id))
