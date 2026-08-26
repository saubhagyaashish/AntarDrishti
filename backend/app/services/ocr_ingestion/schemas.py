import uuid
from datetime import datetime

from pydantic import BaseModel

from app.services.entitlement.models import ActionStatus


class OcrExtractionSchema(BaseModel):
    """Mirrors `BirthProfileCreateRequest`'s birth-data fields (not
    `label` — that's user-chosen, not extractable from a screenshot).
    Date/time are loose strings, not `date`/`time` types: a vision LLM's
    formatting won't always be strict ISO, and PROJECT.md's "always
    surface for confirmation" flow is the real correctness safety net
    here — the user corrects any misread field before it's ever used,
    so a hard validation failure on a slightly-off date string would be
    counterproductive."""

    name: str | None
    birth_date: str | None
    birth_time: str | None
    birth_place: str | None


class OcrScanResponse(BaseModel):
    id: uuid.UUID
    status: ActionStatus
    extracted_data: OcrExtractionSchema | None
    created_at: datetime

    model_config = {"from_attributes": True}
