import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.services.entitlement.service import InsufficientEntitlementError
from app.services.ocr_ingestion.dependencies import get_ocr_ingestion_service
from app.services.ocr_ingestion.schemas import OcrScanResponse
from app.services.ocr_ingestion.service import OcrIngestionService
from app.services.profile.dependencies import get_current_user
from app.services.profile.models import User

router = APIRouter(prefix="/ocr", tags=["OCR Ingestion"])


@router.post(
    "/scan",
    response_model=OcrScanResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a kundali screenshot for OCR extraction (entitlement-gated)",
)
async def create_ocr_scan(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[OcrIngestionService, Depends(get_ocr_ingestion_service)],
    file: UploadFile = File(...),
) -> OcrScanResponse:
    image_bytes = await file.read()
    try:
        ocr_request = await service.create_ocr_scan(
            current_user.id, image_bytes, file.content_type or "image/jpeg"
        )
    except InsufficientEntitlementError as exc:
        raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=str(exc)) from exc
    return OcrScanResponse.model_validate(ocr_request)


@router.get("/scan/{ocr_id}", response_model=OcrScanResponse, summary="Poll for / fetch OCR extraction results")
async def get_ocr_scan(
    ocr_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[OcrIngestionService, Depends(get_ocr_ingestion_service)],
) -> OcrScanResponse:
    ocr_request = await service.get_ocr_request(ocr_id)
    if ocr_request is None or ocr_request.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OCR scan not found")
    return OcrScanResponse.model_validate(ocr_request)
