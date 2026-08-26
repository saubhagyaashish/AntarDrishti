import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.queue import get_queue
from app.core.storage import ObjectStorageClient, strip_exif
from app.services.entitlement.models import PalmAnalysisRequest
from app.services.entitlement.service import EntitlementService
from app.services.palm_analysis.hand_detector import validate_palm_in_frame
from app.services.palm_analysis.jobs import process_palm_job


class PalmValidationError(Exception):
    """A bad upload (no hand / too dark) — distinct from
    InsufficientEntitlementError since it's a 422, not a 402: the
    MediaPipe pre-filter rejects before entitlement is ever touched."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


class PalmAnalysisService:
    def __init__(self, db: AsyncSession, settings: Settings):
        self._db = db
        self._entitlement_service = EntitlementService(db, settings)
        self._storage = ObjectStorageClient(settings)

    async def create_palm_reading(
        self, user_id: uuid.UUID, birth_profile_id: uuid.UUID, image_bytes: bytes, content_type: str
    ) -> PalmAnalysisRequest:
        validation = validate_palm_in_frame(image_bytes)
        if not validation.is_valid:
            raise PalmValidationError(validation.reason or "Invalid palm image")

        stripped = strip_exif(image_bytes)
        image_key = f"palm/{user_id}/{uuid.uuid4().hex}.jpg"
        self._storage.upload(image_key, stripped, content_type)

        palm_request = await self._entitlement_service.check_and_reserve_palm(user_id, birth_profile_id, image_key)
        get_queue().enqueue(process_palm_job, str(palm_request.id))
        return palm_request

    async def get_palm_request(self, palm_request_id: uuid.UUID) -> PalmAnalysisRequest | None:
        return await self._db.get(PalmAnalysisRequest, palm_request_id)
