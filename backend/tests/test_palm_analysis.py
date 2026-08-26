"""API-level tests for palm reading creation/retrieval.

The MediaPipe reject-path test is genuine — no mock, a real blank
(non-hand) image against the real downloaded model, deterministically
zero hands detected. The accept-path (a real hand photo would need to
pass the pre-filter) isn't testable in this environment — no real hand
photo available — so `validate_palm_in_frame` is stubbed for the tests
that need to get past the gate to exercise entitlement behavior. Same
kind of documented gap as the missing Anthropic/Razorpay/Google-Maps
keys, not silently assumed to work.
"""

import io
import uuid

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.entitlement.models import PalmAnalysisRequest
from app.services.entitlement.service import EntitlementService
from app.services.palm_analysis import service as palm_service_module
from app.services.palm_analysis.hand_detector import PalmValidationResult
from app.services.profile.models import User

SIGNUP_BODY = {"email": "palm.user@example.com", "password": "correct-horse-battery-staple"}


def _test_jpeg_bytes(color: str = "white") -> bytes:
    image = Image.new("RGB", (200, 200), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def stub_enqueue(monkeypatch: pytest.MonkeyPatch):
    class _FakeQueue:
        def enqueue(self, func, *args):
            pass

    monkeypatch.setattr(palm_service_module, "get_queue", lambda: _FakeQueue())


async def _signup_and_create_profile(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> tuple[str, uuid.UUID]:
    from app.services.profile import service as profile_service_module
    from app.services.profile.geocoding import GeocodeResult

    async def _fake_geocode_place(place_text: str, settings) -> GeocodeResult:
        return GeocodeResult(latitude=28.6139, longitude=77.2090, formatted_address="New Delhi, India")

    monkeypatch.setattr(profile_service_module, "geocode_place", _fake_geocode_place)

    signup = await client.post("/auth/signup", json=SIGNUP_BODY)
    access_token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    profile_response = await client.post(
        "/profiles",
        json={"label": "Self", "birth_date": "1990-05-15", "birth_time": "10:30:00", "birth_place_text": "New Delhi"},
        headers=headers,
    )
    return access_token, uuid.UUID(profile_response.json()["id"])


async def test_palm_reading_rejects_image_with_no_hand(client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch):
    """The real hard gate: a genuine MediaPipe call against a real
    (blank, well-lit, no-hand) image, no mocking. Must reject with 422
    *before* touching entitlement — zero PalmAnalysisRequest rows
    created, even though this user has no credits to reserve anyway."""
    access_token, profile_id = await _signup_and_create_profile(client, monkeypatch)

    files = {"file": ("palm.jpg", _test_jpeg_bytes("white"), "image/jpeg")}
    response = await client.post(
        f"/profiles/{profile_id}/palm-reading", files=files, headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 422

    rows = (await db_session.scalars(select(PalmAnalysisRequest))).all()
    assert len(rows) == 0


async def test_palm_reading_insufficient_entitlement_returns_402(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    access_token, profile_id = await _signup_and_create_profile(client, monkeypatch)
    monkeypatch.setattr(
        palm_service_module, "validate_palm_in_frame", lambda image_bytes: PalmValidationResult(is_valid=True)
    )

    files = {"file": ("palm.jpg", _test_jpeg_bytes(), "image/jpeg")}
    response = await client.post(
        f"/profiles/{profile_id}/palm-reading", files=files, headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 402


async def test_palm_reading_reserves_and_returns_202(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
):
    access_token, profile_id = await _signup_and_create_profile(client, monkeypatch)
    monkeypatch.setattr(
        palm_service_module, "validate_palm_in_frame", lambda image_bytes: PalmValidationResult(is_valid=True)
    )

    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))
    entitlement_service = EntitlementService(db_session, get_settings())
    await entitlement_service.credit_wallet(user.id, amount=1)

    files = {"file": ("palm.jpg", _test_jpeg_bytes(), "image/jpeg")}
    response = await client.post(
        f"/profiles/{profile_id}/palm-reading", files=files, headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "reserved"
    assert body["extracted_features"] is None


async def test_get_palm_reading_not_found(client: AsyncClient, monkeypatch: pytest.MonkeyPatch):
    access_token, _ = await _signup_and_create_profile(client, monkeypatch)
    response = await client.get(
        f"/palm-reading/{uuid.uuid4()}", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 404
