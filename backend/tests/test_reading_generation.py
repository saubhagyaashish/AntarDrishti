"""API-level tests for reading creation/retrieval, against the isolated
test DB. `ReadingGenerationService.create_reading` enqueues a real RQ
job pointed at the real dev DB (by design — a worker process always
talks to the real database, never a per-request test override), so
these tests stub the enqueue call itself; the actual job execution is
verified live and separately (see the Phase 4 plan's verification
section) rather than folded into this isolated-DB suite.
"""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.entitlement.service import EntitlementService
from app.services.profile import service as profile_service_module
from app.services.profile.geocoding import GeocodeResult
from app.services.profile.models import User
from app.services.reading_generation import service as reading_generation_service_module

SIGNUP_BODY = {"email": "reader@example.com", "password": "correct-horse-battery-staple"}


@pytest.fixture(autouse=True)
def stub_geocoding(monkeypatch: pytest.MonkeyPatch) -> None:
    async def _fake_geocode_place(place_text: str, settings) -> GeocodeResult:
        return GeocodeResult(latitude=28.6139, longitude=77.2090, formatted_address="New Delhi, Delhi, India")

    monkeypatch.setattr(profile_service_module, "geocode_place", _fake_geocode_place)


@pytest.fixture(autouse=True)
def stub_enqueue(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace the real RQ enqueue call with a no-op recorder — these
    tests verify the reservation/HTTP contract, not job execution."""
    calls = []

    class _FakeQueue:
        def enqueue(self, func, *args):
            calls.append((func, args))

    monkeypatch.setattr(reading_generation_service_module, "get_queue", lambda: _FakeQueue())
    return calls


async def _signup_and_create_profile(client: AsyncClient) -> tuple[str, uuid.UUID]:
    signup = await client.post("/auth/signup", json=SIGNUP_BODY)
    access_token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    profile_response = await client.post(
        "/profiles",
        json={"label": "Self", "birth_date": "1990-05-15", "birth_time": "10:30:00", "birth_place_text": "New Delhi"},
        headers=headers,
    )
    return access_token, uuid.UUID(profile_response.json()["id"])


async def test_create_reading_requires_auth(client: AsyncClient):
    response = await client.post("/readings", json={"birth_profile_id": str(uuid.uuid4()), "topic": "general"})
    assert response.status_code == 401


async def test_create_reading_insufficient_entitlement_returns_402(client: AsyncClient):
    access_token, profile_id = await _signup_and_create_profile(client)
    response = await client.post(
        "/readings",
        json={"birth_profile_id": str(profile_id), "topic": "general"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 402


async def test_create_reading_reserves_and_returns_202(client: AsyncClient, db_session: AsyncSession):
    access_token, profile_id = await _signup_and_create_profile(client)

    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))
    entitlement_service = EntitlementService(db_session, get_settings())
    await entitlement_service.credit_wallet(user.id, amount=1)

    response = await client.post(
        "/readings",
        json={"birth_profile_id": str(profile_id), "topic": "career"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "reserved"
    assert body["topic"] == "career"
    assert body["generated_text"] is None


async def test_get_reading_not_visible_to_other_user(client: AsyncClient, db_session: AsyncSession):
    access_token, profile_id = await _signup_and_create_profile(client)

    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))
    entitlement_service = EntitlementService(db_session, get_settings())
    await entitlement_service.credit_wallet(user.id, amount=1)

    create_response = await client.post(
        "/readings",
        json={"birth_profile_id": str(profile_id), "topic": "general"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    reading_id = create_response.json()["id"]

    other_signup = await client.post("/auth/signup", json={"email": "other@example.com", "password": "another-password"})
    other_token = other_signup.json()["access_token"]

    response = await client.get(f"/readings/{reading_id}", headers={"Authorization": f"Bearer {other_token}"})
    assert response.status_code == 404
