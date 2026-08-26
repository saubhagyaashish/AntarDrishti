import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.queue import get_queue
from app.services.entitlement.models import ReadingRequest
from app.services.entitlement.service import EntitlementService
from app.services.reading_generation.jobs import generate_reading_job
from app.services.reading_generation.topics import ReadingTopic


class ReadingGenerationService:
    def __init__(self, db: AsyncSession, settings: Settings):
        self._db = db
        self._entitlement_service = EntitlementService(db, settings)

    async def create_reading(
        self, user_id: uuid.UUID, birth_profile_id: uuid.UUID, topic: ReadingTopic
    ) -> ReadingRequest:
        """Reserve entitlement, then enqueue the LLM call — the request
        thread never waits on the LLM (PROJECT.md §4.8)."""
        reading_request = await self._entitlement_service.check_and_reserve(user_id, birth_profile_id, topic)
        get_queue().enqueue(generate_reading_job, str(reading_request.id))
        return reading_request

    async def get_reading(self, reading_request_id: uuid.UUID) -> ReadingRequest | None:
        return await self._db.get(ReadingRequest, reading_request_id)
