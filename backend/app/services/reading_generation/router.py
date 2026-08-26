import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.services.entitlement.service import InsufficientEntitlementError
from app.services.profile.dependencies import get_current_user
from app.services.profile.models import User
from app.services.reading_generation.dependencies import get_reading_generation_service
from app.services.reading_generation.schemas import ReadingCreateRequest, ReadingResponse
from app.services.reading_generation.service import ReadingGenerationService

router = APIRouter(prefix="/readings", tags=["Reading Generation"])


@router.post(
    "",
    response_model=ReadingResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Request a personalized reading (entitlement-gated)",
)
async def create_reading(
    body: ReadingCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ReadingGenerationService, Depends(get_reading_generation_service)],
) -> ReadingResponse:
    try:
        reading_request = await service.create_reading(current_user.id, body.birth_profile_id, body.topic)
    except InsufficientEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    return ReadingResponse.model_validate(reading_request)


@router.get("/{reading_id}", response_model=ReadingResponse, summary="Poll for / fetch a generated reading")
async def get_reading(
    reading_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[ReadingGenerationService, Depends(get_reading_generation_service)],
) -> ReadingResponse:
    reading_request = await service.get_reading(reading_id)
    if reading_request is None or reading_request.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reading not found")
    return ReadingResponse.model_validate(reading_request)
