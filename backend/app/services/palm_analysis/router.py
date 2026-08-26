import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.services.entitlement.service import InsufficientEntitlementError
from app.services.palm_analysis.dependencies import get_palm_analysis_service
from app.services.palm_analysis.schemas import PalmReadingResponse
from app.services.palm_analysis.service import PalmAnalysisService, PalmValidationError
from app.services.profile.dependencies import get_current_user
from app.services.profile.models import User

router = APIRouter(tags=["Palm Analysis"])


@router.post(
    "/profiles/{profile_id}/palm-reading",
    response_model=PalmReadingResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a palm photo for analysis (MediaPipe pre-filter + entitlement-gated)",
)
async def create_palm_reading(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PalmAnalysisService, Depends(get_palm_analysis_service)],
    file: UploadFile = File(...),
) -> PalmReadingResponse:
    image_bytes = await file.read()
    try:
        palm_request = await service.create_palm_reading(
            current_user.id, profile_id, image_bytes, file.content_type or "image/jpeg"
        )
    except PalmValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=exc.reason) from exc
    except InsufficientEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    return PalmReadingResponse.model_validate(palm_request)


@router.get(
    "/palm-reading/{palm_id}", response_model=PalmReadingResponse, summary="Poll for / fetch palm analysis results"
)
async def get_palm_reading(
    palm_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[PalmAnalysisService, Depends(get_palm_analysis_service)],
) -> PalmReadingResponse:
    palm_request = await service.get_palm_request(palm_id)
    if palm_request is None or palm_request.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Palm reading not found")
    return PalmReadingResponse.model_validate(palm_request)
