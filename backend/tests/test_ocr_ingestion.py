"""API-level tests for OCR scan creation/retrieval, against the isolated
test DB but **real MinIO** (already-running infra, same treatment as
Postgres/Redis elsewhere in this suite — only the RQ enqueue call is
stubbed, matching test_reading_generation.py's pattern, since actual
job execution needs a running worker).
"""

import io
import uuid

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.entitlement.service import EntitlementService
from app.services.ocr_ingestion import service as ocr_service_module
from app.services.profile.models import User

SIGNUP_BODY = {"email": "ocr.user@example.com", "password": "correct-horse-battery-staple"}


def _test_jpeg_bytes() -> bytes:
    image = Image.new("RGB", (100, 100), color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def stub_enqueue(monkeypatch: pytest.MonkeyPatch):
    class _FakeQueue:
        def enqueue(self, func, *args):
            pass

    monkeypatch.setattr(ocr_service_module, "get_queue", lambda: _FakeQueue())


async def _signup(client: AsyncClient) -> str:
    response = await client.post("/auth/signup", json=SIGNUP_BODY)
    return response.json()["access_token"]


async def test_ocr_scan_requires_auth(client: AsyncClient):
    files = {"file": ("test.jpg", _test_jpeg_bytes(), "image/jpeg")}
    response = await client.post("/ocr/scan", files=files)
    assert response.status_code == 401


async def test_ocr_scan_insufficient_entitlement_returns_402(client: AsyncClient):
    access_token = await _signup(client)
    files = {"file": ("test.jpg", _test_jpeg_bytes(), "image/jpeg")}
    response = await client.post("/ocr/scan", files=files, headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 402


async def test_ocr_scan_reserves_and_returns_202(client: AsyncClient, db_session: AsyncSession):
    access_token = await _signup(client)
    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))
    entitlement_service = EntitlementService(db_session, get_settings())
    await entitlement_service.credit_wallet(user.id, amount=1)

    files = {"file": ("test.jpg", _test_jpeg_bytes(), "image/jpeg")}
    response = await client.post("/ocr/scan", files=files, headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "reserved"
    assert body["extracted_data"] is None


async def test_get_ocr_scan_not_visible_to_other_user(client: AsyncClient, db_session: AsyncSession):
    access_token = await _signup(client)
    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))
    entitlement_service = EntitlementService(db_session, get_settings())
    await entitlement_service.credit_wallet(user.id, amount=1)

    files = {"file": ("test.jpg", _test_jpeg_bytes(), "image/jpeg")}
    create_response = await client.post("/ocr/scan", files=files, headers={"Authorization": f"Bearer {access_token}"})
    ocr_id = create_response.json()["id"]

    other_signup = await client.post(
        "/auth/signup", json={"email": "other.ocr@example.com", "password": "another-password"}
    )
    other_token = other_signup.json()["access_token"]

    response = await client.get(f"/ocr/scan/{ocr_id}", headers={"Authorization": f"Bearer {other_token}"})
    assert response.status_code == 404


async def test_get_ocr_scan_not_found(client: AsyncClient):
    access_token = await _signup(client)
    response = await client.get(
        f"/ocr/scan/{uuid.uuid4()}", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 404
