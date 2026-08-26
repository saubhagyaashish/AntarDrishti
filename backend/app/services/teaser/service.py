"""Free Teaser Tier orchestration (PROJECT.md §6/§8, Phase 7). No DB
session, no entitlement call, no RQ job — deliberately: the whole point
of this tier is that it's cheap, instant, and gate-free, and that
absence of a data-layer dependency is itself what makes it
"architecturally incapable of triggering the paid pipeline" (not an
access-control check bolted onto a shared code path).
"""

from app.core.config import Settings
from app.services.llm.factory import get_teaser_client
from app.services.reading_generation.topics import ReadingTopic
from app.services.teaser.cache import TeaserCacheStore
from app.services.teaser.prompts import build_teaser_prompt

# Not real chart JSON (there is none for a generic teaser) — a short
# static system instruction passed through the same `chart_context`
# slot `NarrativeClient.generate_stream` already has, so no Protocol
# change is needed to reuse Phase 4's abstraction here.
_TEASER_SYSTEM_CONTEXT = (
    "You are generating free, generic, non-personalized Vedic astrology "
    "teaser content for a specific zodiac sign, not for any individual."
)


class TeaserService:
    def __init__(self, settings: Settings, cache: TeaserCacheStore):
        self._settings = settings
        self._cache = cache

    async def get_teaser(self, sign: int, topic: ReadingTopic) -> str:
        async def _generate() -> str:
            prompt = build_teaser_prompt(sign, topic)
            client = get_teaser_client(self._settings)
            chunks = [
                chunk
                async for chunk in client.generate_stream(
                    prompt=prompt,
                    temperature=self._settings.llm.teaser_temperature,
                    chart_context=_TEASER_SYSTEM_CONTEXT,
                )
            ]
            return "".join(chunks)

        return await self._cache.get_or_generate(sign, topic, _generate)
