"""Tests for DPDP self-serve deletion (PROJECT.md §6.5): `DELETE
/account` anonymizes PII while keeping ledger-referenced row shells
intact, hard-deletes uploaded images immediately, and closes the
stateless-JWT gap (a token issued before deletion must stop
authenticating right away, not just once it naturally expires). Runs
against the isolated test DB but real MinIO — same treatment as
test_ocr_ingestion.py.
"""

import io
import uuid
from datetime import date, time

import pytest
from botocore.exceptions import ClientError
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.storage import ObjectStorageClient
from app.services.entitlement.models import (
    ActionStatus,
    CreditTransaction,
    CreditTransactionType,
    EntitlementSource,
    OcrRequest,
    PalmAnalysisRequest,
    ReadingRequest,
    Wallet,
)
from app.services.profile.auth import verify_password
from app.services.profile.models import BirthProfile, User
from app.services.reading_generation.topics import ReadingTopic

SIGNUP_BODY = {"email": "delete.me@example.com", "password": "correct-horse-battery-staple"}


def _test_jpeg_bytes() -> bytes:
    image = Image.new("RGB", (10, 10), color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


async def _signup(client: AsyncClient) -> str:
    response = await client.post("/auth/signup", json=SIGNUP_BODY)
    return response.json()["access_token"]


async def test_delete_account_requires_auth(client: AsyncClient):
    response = await client.delete("/account")
    assert response.status_code == 401


async def test_delete_account_anonymizes_pii_and_preserves_ledger(client: AsyncClient, db_session: AsyncSession):
    access_token = await _signup(client)
    headers = {"Authorization": f"Bearer {access_token}"}
    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))
    original_hashed_password = user.hashed_password

    profile = BirthProfile(
        user_id=user.id, label="Self", birth_date=date(1990, 5, 15), birth_time=time(10, 30),
        birth_place_text="New Delhi", latitude=28.6139, longitude=77.2090, timezone="Asia/Kolkata",
    )
    db_session.add(profile)
    await db_session.flush()

    wallet = Wallet(user_id=user.id, credit_balance=5)
    db_session.add(wallet)
    await db_session.flush()

    reading = ReadingRequest(
        user_id=user.id, birth_profile_id=profile.id, topic=ReadingTopic.GENERAL,
        entitlement_source=EntitlementSource.CREDIT, status=ActionStatus.COMPLETED, credit_cost=1,
        prompt_version="v1", narrative_provider="anthropic", narrative_model="claude-sonnet-5",
        generated_text="a very personal reading",
    )
    db_session.add(reading)
    await db_session.flush()

    ledger_entry = CreditTransaction(
        wallet_id=wallet.id, transaction_type=CreditTransactionType.CONSUME, amount=0, reading_request_id=reading.id,
    )
    db_session.add(ledger_entry)
    await db_session.commit()

    response = await client.delete("/account", headers=headers)
    assert response.status_code == 204

    await db_session.refresh(user)
    await db_session.refresh(profile)
    await db_session.refresh(reading)

    assert user.deleted_at is not None
    assert user.email.startswith("deleted-")
    assert user.email.endswith("@antardrishti.invalid")
    assert not verify_password(SIGNUP_BODY["password"], user.hashed_password)
    assert user.hashed_password != original_hashed_password

    assert profile.label is None
    assert profile.birth_date is None
    assert profile.birth_time is None
    assert profile.birth_place_text is None
    assert profile.latitude is None
    assert profile.longitude is None
    assert profile.timezone == "Asia/Kolkata"  # not PII, left intact

    assert reading.generated_text is None
    assert reading.status == ActionStatus.COMPLETED  # row shell/status untouched

    # Ledger integrity: the CreditTransaction's FK still resolves to a
    # real (if anonymized) ReadingRequest row — no orphan — and the
    # wallet balance itself is untouched.
    resolved = await db_session.get(ReadingRequest, ledger_entry.reading_request_id)
    assert resolved is not None
    refreshed_wallet = await db_session.get(Wallet, wallet.id)
    assert refreshed_wallet.credit_balance == 5


async def test_delete_account_removes_minio_objects_and_nulls_extracted_data(
    client: AsyncClient, db_session: AsyncSession
):
    access_token = await _signup(client)
    headers = {"Authorization": f"Bearer {access_token}"}
    user = await db_session.scalar(select(User).where(User.email == SIGNUP_BODY["email"]))

    storage = ObjectStorageClient(get_settings())
    ocr_key = f"ocr/{user.id}/{uuid.uuid4().hex}.jpg"
    palm_key = f"palm/{user.id}/{uuid.uuid4().hex}.jpg"
    image_bytes = _test_jpeg_bytes()
    storage.upload(ocr_key, image_bytes, "image/jpeg")
    storage.upload(palm_key, image_bytes, "image/jpeg")

    profile = BirthProfile(
        user_id=user.id, label="Self", birth_date=date(1990, 5, 15), birth_time=time(10, 30),
        birth_place_text="New Delhi", latitude=28.6139, longitude=77.2090, timezone="Asia/Kolkata",
    )
    ocr_request = OcrRequest(
        user_id=user.id, entitlement_source=EntitlementSource.CREDIT, status=ActionStatus.COMPLETED,
        credit_cost=1, image_object_key=ocr_key, extracted_data={"name": "Test Person"},
    )
    db_session.add_all([profile, ocr_request])
    await db_session.flush()

    palm_request = PalmAnalysisRequest(
        user_id=user.id, birth_profile_id=profile.id, entitlement_source=EntitlementSource.CREDIT,
        status=ActionStatus.COMPLETED, credit_cost=1, image_object_key=palm_key,
        extracted_features={"heart_line": "deep and clear"},
    )
    db_session.add(palm_request)
    await db_session.commit()

    response = await client.delete("/account", headers=headers)
    assert response.status_code == 204

    await db_session.refresh(ocr_request)
    await db_session.refresh(palm_request)
    assert ocr_request.extracted_data is None
    assert palm_request.extracted_features is None

    with pytest.raises(ClientError):
        storage.download(ocr_key)
    with pytest.raises(ClientError):
        storage.download(palm_key)


async def test_deleted_user_tokens_stop_authenticating(client: AsyncClient):
    access_token = await _signup(client)
    headers = {"Authorization": f"Bearer {access_token}"}

    delete_response = await client.delete("/account", headers=headers)
    assert delete_response.status_code == 204

    response = await client.get("/profiles", headers=headers)
    assert response.status_code == 401
