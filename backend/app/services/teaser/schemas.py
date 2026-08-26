from pydantic import BaseModel

from app.services.reading_generation.topics import ReadingTopic


class TeaserResponse(BaseModel):
    sign: int
    sign_name: str
    topic: ReadingTopic
    content: str
