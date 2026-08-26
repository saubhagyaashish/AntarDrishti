import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.queue import get_queue
from app.core.storage import ObjectStorageClient, strip_exif
from app.services.entitlement.models import OcrRequest
from app.services.entitlement.service import EntitlementService
from app.services.ocr_ingestion.jobs import process_ocr_job


class OcrIngestionService:
    def __init__(self, db: AsyncSession, settings: Settings):
        self._db = db
        self._entitlement_service = EntitlementService(db, settings)
        self._storage = ObjectStorageClient(settings)

    async def create_ocr_scan(self, user_id: uuid.UUID, image_bytes: bytes, content_type: str) -> OcrRequest:
        stripped = strip_exif(image_bytes)
        image_key = f"ocr/{user_id}/{uuid.uuid4().hex}.jpg"
        self._storage.upload(image_key, stripped, content_type)

        ocr_request = await self._entitlement_service.check_and_reserve_ocr(user_id, image_key)
        get_queue().enqueue(process_ocr_job, str(ocr_request.id))
        return ocr_request

    async def get_ocr_request(self, ocr_request_id: uuid.UUID) -> OcrRequest | None:
        return await self._db.get(OcrRequest, ocr_request_id)
