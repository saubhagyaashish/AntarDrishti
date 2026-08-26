import hashlib
import hmac
import json
import uuid

import jwt as pyjwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.entitlement.models import Wallet
from app.services.payments import client as razorpay_client_module

TEST_WEBHOOK_SECRET = "test_webhook_secret"
SIGNUP_BODY = {"email": "payer@example.com", "password": "correct-horse-battery-staple"}


@pytest.fixture(autouse=True)
def fixed_webhook_secret():
    """The webhook handler and the test's own signature computation must
    agree on a secret — pin it rather than depending on whatever's in
    the developer's real .env (which shouldn't matter for these tests)."""
    settings = get_settings()
    original = settings.payment.razorpay_webhook_secret
    settings.payment.razorpay_webhook_secret = TEST_WEBHOOK_SECRET
    yield
    settings.payment.razorpay_webhook_secret = original


@pytest.fixture(autouse=True)
def stub_razorpay_order_and_subscription_creation(monkeypatch: pytest.MonkeyPatch):
    """Checkout endpoints call Razorpay's real API to create an
    order/subscription — stub those two calls so tests are hermetic and
    don't require real API credentials. Signature verification is
    untouched (real HMAC, tested directly)."""

    def _fake_create_order(self, amount_inr: int, receipt: str, notes: dict[str, str]) -> dict:
        return {"id": f"order_fake_{uuid.uuid4().hex[:8]}", "amount": amount_inr * 100, "currency": "INR"}

    def _fake_create_subscription(self, plan_id: str, total_count: int, notes: dict[str, str]) -> dict:
        return {"id": f"sub_fake_{uuid.uuid4().hex[:8]}"}

    monkeypatch.setattr(razorpay_client_module.RazorpayClient, "create_order", _fake_create_order)
    monkeypatch.setattr(razorpay_client_module.RazorpayClient, "create_subscription", _fake_create_subscription)


def _sign(body: bytes) -> str:
    return hmac.new(TEST_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()


async def _signup_and_get_user_id(client: AsyncClient) -> tuple[str, uuid.UUID]:
    response = await client.post("/auth/signup", json=SIGNUP_BODY)
    access_token = response.json()["access_token"]
    settings = get_settings()
    payload = pyjwt.decode(access_token, settings.auth.jwt_secret_key, algorithms=[settings.auth.jwt_algorithm])
    return access_token, uuid.UUID(payload["sub"])


def _payment_captured_payload(user_id: uuid.UUID, purchase_type: str, extra_notes: dict[str, str] | None = None) -> bytes:
    notes = {"user_id": str(user_id), "purchase_type": purchase_type, **(extra_notes or {})}
    payload = {
        "entity": "event",
        "event": "payment.captured",
        "payload": {"payment": {"entity": {"id": f"pay_{uuid.uuid4().hex[:10]}", "notes": notes}}},
    }
    return json.dumps(payload).encode()


async def test_checkout_day_pass_returns_order(client: AsyncClient):
    access_token, _ = await _signup_and_get_user_id(client)
    response = await client.post("/payments/checkout/day-pass", headers={"Authorization": f"Bearer {access_token}"})
    assert response.status_code == 201
    body = response.json()
    assert body["order_id"].startswith("order_fake_")
    assert body["amount"] == get_settings().payment.day_pass_price_inr * 100


async def test_checkout_requires_auth(client: AsyncClient):
    response = await client.post("/payments/checkout/day-pass")
    assert response.status_code == 401


async def test_webhook_rejects_invalid_signature(client: AsyncClient):
    body = _payment_captured_payload(uuid.uuid4(), "day_pass")
    response = await client.post(
        "/payments/webhooks/razorpay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": "not-the-real-signature",
            "X-Razorpay-Event-Id": f"evt_{uuid.uuid4().hex[:10]}",
        },
    )
    assert response.status_code == 400


async def test_webhook_day_pass_purchase_grants_day_pass(client: AsyncClient):
    _, user_id = await _signup_and_get_user_id(client)
    body = _payment_captured_payload(user_id, "day_pass")
    response = await client.post(
        "/payments/webhooks/razorpay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign(body),
            "X-Razorpay-Event-Id": f"evt_{uuid.uuid4().hex[:10]}",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "processed"


async def test_webhook_credits_purchase_credits_wallet(client: AsyncClient):
    _, user_id = await _signup_and_get_user_id(client)
    body = _payment_captured_payload(user_id, "credits", {"credit_amount": "5"})
    response = await client.post(
        "/payments/webhooks/razorpay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": _sign(body),
            "X-Razorpay-Event-Id": f"evt_{uuid.uuid4().hex[:10]}",
        },
    )
    assert response.status_code == 200


async def test_webhook_duplicate_event_id_processed_only_once(client: AsyncClient, db_session: AsyncSession):
    _, user_id = await _signup_and_get_user_id(client)
    body = _payment_captured_payload(user_id, "credits", {"credit_amount": "5"})
    event_id = f"evt_{uuid.uuid4().hex[:10]}"
    headers = {"Content-Type": "application/json", "X-Razorpay-Signature": _sign(body), "X-Razorpay-Event-Id": event_id}

    first = await client.post("/payments/webhooks/razorpay", content=body, headers=headers)
    second = await client.post("/payments/webhooks/razorpay", content=body, headers=headers)

    assert first.status_code == 200
    assert first.json()["status"] == "processed"
    assert second.status_code == 200
    assert second.json()["status"] == "already_processed"

    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
    assert wallet.credit_balance == 5  # not 10 — the duplicate delivery must not double-credit
