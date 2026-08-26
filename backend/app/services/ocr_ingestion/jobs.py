"""The RQ job that actually calls the vision-LLM extraction — runs in
`app/worker.py`'s process, off the request thread (same pattern as
Phase 4's reading_generation/jobs.py).
"""

import asyncio
import time
import uuid

from app.core.config import get_settings
from app.core.db import async_session_factory
from app.core.logging import get_logger
from app.core.storage import ObjectStorageClient
from app.core.worker_loop import run_coro_sync
from app.services.entitlement.models import OcrRequest
from app.services.entitlement.service import EntitlementService
from app.services.llm.factory import get_extraction_client
from app.services.ocr_ingestion.prompts import OCR_EXTRACTION_PROMPT
from app.services.ocr_ingestion.schemas import OcrExtractionSchema

_log = get_logger(__name__)


def _completeness(extracted: OcrExtractionSchema) -> float:
    """Fraction of non-null extracted fields — a proxy for OCR
    confidence (PROJECT.md §7) that needs no schema/prompt change: the
    model already returns null for anything it can't read confidently
    (Phase 4/5 convention), this just aggregates that into one number."""
    values = extracted.model_dump().values()
    return sum(1 for v in values if v is not None) / len(values)


async def _run(ocr_request_id: str) -> None:
    settings = get_settings()
    storage = ObjectStorageClient(settings)

    async with async_session_factory() as db:
        ocr_request = await db.get(OcrRequest, uuid.UUID(ocr_request_id))
        if ocr_request is None:
            return

        entitlement_service = EntitlementService(db, settings)
        try:
            image_bytes = storage.download(ocr_request.image_object_key)
            extraction_client = get_extraction_client(settings)

            start = time.perf_counter()
            extracted = await extraction_client.extract(image_bytes, OCR_EXTRACTION_PROMPT, OcrExtractionSchema)
            duration_ms = (time.perf_counter() - start) * 1000

            _log.info(
                "ocr_extraction_completed",
                ocr_request_id=ocr_request_id,
                provider=settings.llm.extraction_provider,
                duration_ms=round(duration_ms, 2),
                completeness=round(_completeness(extracted), 2),
            )

            ocr_request.extracted_data = extracted.model_dump()
            await db.commit()

            await entitlement_service.confirm_success_ocr(ocr_request.id)
        except Exception:
            _log.warning("ocr_extraction_failed", ocr_request_id=ocr_request_id, exc_info=True)
            await entitlement_service.refund_ocr_on_failure(ocr_request.id)
            raise


def process_ocr_job(ocr_request_id: str) -> None:
    run_coro_sync(_run(ocr_request_id))
