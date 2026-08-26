"""The RQ job for palm feature extraction — runs after the MediaPipe
pre-filter (service.py) has already synchronously rejected bad uploads,
so by the time this job runs, entitlement has already been reserved and
a hand was confirmed present. Same shape as ocr_ingestion/jobs.py.
"""

import asyncio
import time
import uuid

from app.core.config import get_settings
from app.core.db import async_session_factory
from app.core.logging import get_logger
from app.core.storage import ObjectStorageClient
from app.core.worker_loop import run_coro_sync
from app.services.entitlement.models import PalmAnalysisRequest
from app.services.entitlement.service import EntitlementService
from app.services.llm.factory import get_extraction_client
from app.services.palm_analysis.prompts import PALM_EXTRACTION_PROMPT
from app.services.palm_analysis.schemas import PalmFeaturesSchema

_log = get_logger(__name__)


async def _run(palm_request_id: str) -> None:
    settings = get_settings()
    storage = ObjectStorageClient(settings)

    async with async_session_factory() as db:
        palm_request = await db.get(PalmAnalysisRequest, uuid.UUID(palm_request_id))
        if palm_request is None:
            return

        entitlement_service = EntitlementService(db, settings)
        try:
            start = time.perf_counter()
            image_bytes = storage.download(palm_request.image_object_key)
            extraction_client = get_extraction_client(settings)
            extracted = await extraction_client.extract(image_bytes, PALM_EXTRACTION_PROMPT, PalmFeaturesSchema)
            duration_ms = (time.perf_counter() - start) * 1000

            values = extracted.model_dump().values()
            completeness = sum(1 for v in values if v is not None) / len(values)
            _log.info(
                "palm_extraction_completed",
                palm_request_id=palm_request_id,
                provider=settings.llm.extraction_provider,
                duration_ms=round(duration_ms, 2),
                completeness=round(completeness, 2),
            )

            palm_request.extracted_features = extracted.model_dump()
            await db.commit()

            await entitlement_service.confirm_success_palm(palm_request.id)
        except Exception:
            _log.warning("palm_extraction_failed", palm_request_id=palm_request_id, exc_info=True)
            await entitlement_service.refund_palm_on_failure(palm_request.id)
            raise


def process_palm_job(palm_request_id: str) -> None:
    run_coro_sync(_run(palm_request_id))
