import uuid
from datetime import datetime

from pydantic import BaseModel

from app.services.entitlement.models import ActionStatus
from app.services.reading_generation.topics import ReadingTopic


class ReadingCreateRequest(BaseModel):
    birth_profile_id: uuid.UUID
    topic: ReadingTopic


class ReadingResponse(BaseModel):
    id: uuid.UUID
    topic: ReadingTopic
    status: ActionStatus
    generated_text: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
