import uuid
from datetime import datetime

from pydantic import BaseModel

from app.services.entitlement.models import ActionStatus


class PalmFeaturesSchema(BaseModel):
    """Structured descriptive fields per major palm line, plus an authentic
    Hastarekha (palmistry) Bhavishyavani interpretation based on the lines."""

    heart_line: str | None = None
    head_line: str | None = None
    life_line: str | None = None
    fate_line: str | None = None
    overall_impression: str | None = None
    bhavishyavani: str | None = None


class PalmReadingResponse(BaseModel):
    id: uuid.UUID
    status: ActionStatus
    extracted_features: PalmFeaturesSchema | None
    created_at: datetime

    model_config = {"from_attributes": True}
