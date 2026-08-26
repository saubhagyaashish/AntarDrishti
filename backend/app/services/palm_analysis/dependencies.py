from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.services.palm_analysis.service import PalmAnalysisService


def get_palm_analysis_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PalmAnalysisService:
    return PalmAnalysisService(db, settings)
