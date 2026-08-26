from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.services.ocr_ingestion.service import OcrIngestionService


def get_ocr_ingestion_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> OcrIngestionService:
    return OcrIngestionService(db, settings)
