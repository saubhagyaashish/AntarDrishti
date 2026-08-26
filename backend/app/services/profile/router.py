import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.services.chart_calc.schemas import ChartResult
from app.services.profile.auth import (
    InvalidTokenError,
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.services.profile.account_deletion import AccountDeletionService
from app.services.profile.dependencies import get_account_deletion_service, get_current_user, get_profile_service
from app.services.profile.geocoding import GeocodingError
from app.services.profile.models import User
from app.services.profile.schemas import (
    BirthProfileCreateRequest,
    BirthProfileResponse,
    LoginRequest,
    RefreshRequest,
    SignupRequest,
    TokenResponse,
)
from app.services.profile.service import EmailAlreadyRegisteredError, InvalidCredentialsError, ProfileService

router = APIRouter()


def _tokens_for(user: User, settings: Settings) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, settings),
        refresh_token=create_refresh_token(user.id, settings),
    )


@router.post(
    "/auth/signup",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Auth"],
    summary="Create an account",
)
async def signup(
    body: SignupRequest,
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    try:
        user = await profile_service.signup(body.email, body.password)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered") from exc
    return _tokens_for(user, settings)


@router.post("/auth/login", response_model=TokenResponse, tags=["Auth"], summary="Log in")
async def login(
    body: LoginRequest,
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    try:
        user = await profile_service.authenticate(body.email, body.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password") from exc
    return _tokens_for(user, settings)


@router.post(
    "/auth/refresh", response_model=TokenResponse, tags=["Auth"], summary="Exchange a refresh token for a new pair"
)
async def refresh(
    body: RefreshRequest,
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    try:
        user_id = decode_token(body.refresh_token, TokenType.REFRESH, settings)
    except InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token") from exc

    user = await profile_service.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return _tokens_for(user, settings)


@router.post(
    "/profiles",
    response_model=BirthProfileResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Profiles"],
    summary="Create a birth profile (self or family member)",
)
async def create_profile(
    body: BirthProfileCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
) -> BirthProfileResponse:
    try:
        return await profile_service.create_birth_profile(
            current_user.id, body.label, body.birth_date, body.birth_time, body.birth_place_text
        )
    except GeocodingError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.delete(
    "/account",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Account"],
    summary="Delete your account (DPDP self-serve deletion)",
)
async def delete_account(
    current_user: Annotated[User, Depends(get_current_user)],
    deletion_service: Annotated[AccountDeletionService, Depends(get_account_deletion_service)],
) -> None:
    """DPDP self-serve deletion (PROJECT.md §6.5) — anonymizes this
    account and hard-deletes its uploaded images; acts only on the
    authenticated caller, no admin-on-behalf-of for MVP."""
    await deletion_service.delete_account(current_user.id)


@router.get(
    "/profiles", response_model=list[BirthProfileResponse], tags=["Profiles"], summary="List your birth profiles"
)
async def list_profiles(
    current_user: Annotated[User, Depends(get_current_user)],
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
) -> list[BirthProfileResponse]:
    profiles = await profile_service.list_birth_profiles(current_user.id)
    # Chart summary isn't stored on the row; list view intentionally
    # omits it rather than recomputing per profile per request — full
    # chart retrieval belongs to a dedicated reading endpoint (Phase 4).
    return [
        BirthProfileResponse(
            id=p.id,
            label=p.label,
            birth_date=p.birth_date,
            birth_time=p.birth_time,
            birth_place_text=p.birth_place_text,
            latitude=p.latitude,
            longitude=p.longitude,
            timezone=p.timezone,
            created_at=p.created_at,
            chart_summary=None,
        )
        for p in profiles
    ]


@router.get(
    "/profiles/{profile_id}/chart",
    response_model=ChartResult,
    tags=["Profiles"],
    summary="Get the full computed chart for a birth profile",
)
async def get_profile_chart(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ChartResult:
    chart = await profile_service.get_chart(current_user.id, profile_id)
    if chart is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return chart
