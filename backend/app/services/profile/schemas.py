import uuid
from datetime import date, datetime, time

from pydantic import BaseModel, EmailStr


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class BirthProfileCreateRequest(BaseModel):
    label: str
    birth_date: date
    birth_time: time
    birth_place_text: str


class ChartSummary(BaseModel):
    """Lightweight proof the chart_calc engine actually ran and cached
    successfully — the full reading pipeline is Phase 4's job."""

    ascendant_sign: int
    moon_sign: int


class BirthProfileResponse(BaseModel):
    id: uuid.UUID
    label: str
    birth_date: date
    birth_time: time
    birth_place_text: str
    latitude: float
    longitude: float
    timezone: str
    created_at: datetime
    # Populated on profile creation (proves the chart engine ran and
    # cached successfully). Omitted on list views — retrieving a full
    # chart is a dedicated reading endpoint's job (Phase 4), and
    # recomputing/refetching it per row on every list request would be
    # wasteful.
    chart_summary: ChartSummary | None = None

    model_config = {"from_attributes": True}
