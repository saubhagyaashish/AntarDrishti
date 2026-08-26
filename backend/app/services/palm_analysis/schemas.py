import uuid
from datetime import datetime

from pydantic import BaseModel

from app.services.entitlement.models import ActionStatus


class PalmFeaturesSchema(BaseModel):
    """Structured descriptive fields per major palm line — what's
    visible, not diagnostic claims (PROJECT.md §4.4: "vision LLM
    describes palm features in a structured format")."""

    heart_line: str | None
    head_line: str | None
    life_line: str | None
    fate_line: str | None
    overall_impression: str | None


class PalmReadingResponse(BaseModel):
    id: uuid.UUID
    status: ActionStatus
    extracted_features: PalmFeaturesSchema | None
    created_at: datetime

    model_config = {"from_attributes": True}
