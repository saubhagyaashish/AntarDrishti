"""Checkout initiation (client-facing, creates a Razorpay order/
subscription to hand to the client SDK) and the webhook handler (the
only writer of Subscription.status and Wallet.credit_balance for
purchases, per PROJECT.md §4.7 / principle 6 — payment truth lives in
verified webhooks, never in a client callback).
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.services.entitlement.dependencies import get_entitlement_service
from app.services.entitlement.models import SubscriptionStatus
from app.services.entitlement.service import EntitlementService
from app.services.payments.client import RazorpayClient
from app.services.payments.dependencies import get_razorpay_client
from app.services.payments.models import ProcessedWebhookEvent
from app.services.payments.schemas import OrderCheckoutResponse, SubscriptionCheckoutResponse
from app.services.profile.dependencies import get_current_user
from app.services.profile.models import User

router = APIRouter(prefix="/payments", tags=["Payments"])


def _create_order_checkout(
    razorpay_client: RazorpayClient, settings: Settings, amount_inr: int, receipt_prefix: str, notes: dict[str, str]
) -> OrderCheckoutResponse:
    try:
        order = razorpay_client.create_order(
            amount_inr=amount_inr, receipt=f"{receipt_prefix}_{uuid.uuid4().hex[:12]}", notes=notes
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Payment provider error") from exc

    return OrderCheckoutResponse(
        order_id=order["id"], amount=order["amount"], currency=order["currency"], key_id=settings.payment.razorpay_key_id
    )


@router.post(
    "/checkout/day-pass",
    response_model=OrderCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a day-pass checkout (₹49/24h unlimited)",
)
async def checkout_day_pass(
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    razorpay_client: Annotated[RazorpayClient, Depends(get_razorpay_client)],
) -> OrderCheckoutResponse:
    return _create_order_checkout(
        razorpay_client,
        settings,
        settings.payment.day_pass_price_inr,
        "daypass",
        {"user_id": str(current_user.id), "purchase_type": "day_pass"},
    )


@router.post(
    "/checkout/credits",
    response_model=OrderCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a credit-pack checkout",
)
async def checkout_credits(
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    razorpay_client: Annotated[RazorpayClient, Depends(get_razorpay_client)],
) -> OrderCheckoutResponse:
    return _create_order_checkout(
        razorpay_client,
        settings,
        settings.payment.credit_pack_price_inr,
        "credits",
        {
            "user_id": str(current_user.id),
            "purchase_type": "credits",
            "credit_amount": str(settings.payment.credit_pack_size),
        },
    )


@router.post(
    "/checkout/subscription",
    response_model=SubscriptionCheckoutResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start a subscription checkout (unlimited, ad-free)",
)
async def checkout_subscription(
    current_user: Annotated[User, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
    razorpay_client: Annotated[RazorpayClient, Depends(get_razorpay_client)],
) -> SubscriptionCheckoutResponse:
    if not settings.payment.razorpay_subscription_plan_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Subscription plan is not configured"
        )
    try:
        subscription = razorpay_client.create_subscription(
            plan_id=settings.payment.razorpay_subscription_plan_id,
            total_count=12,
            notes={"user_id": str(current_user.id)},
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Payment provider error") from exc

    return SubscriptionCheckoutResponse(subscription_id=subscription["id"], key_id=settings.payment.razorpay_key_id)


async def _handle_payment_captured(payload: dict, entitlement_service: EntitlementService) -> None:
    payment_entity = payload["payload"]["payment"]["entity"]
    notes = payment_entity.get("notes") or {}
    purchase_type = notes.get("purchase_type")
    if purchase_type is None or "user_id" not in notes:
        return  # not a purchase this handler is responsible for (e.g. a subscription-linked charge)

    user_id = uuid.UUID(notes["user_id"])
    if purchase_type == "day_pass":
        await entitlement_service.grant_day_pass(user_id, payment_entity["id"])
    elif purchase_type == "credits":
        await entitlement_service.credit_wallet(user_id, int(notes["credit_amount"]))


async def _handle_subscription_status_event(
    payload: dict, entitlement_service: EntitlementService, status_value: SubscriptionStatus
) -> None:
    sub_entity = payload["payload"]["subscription"]["entity"]
    notes = sub_entity.get("notes") or {}
    if "user_id" not in notes:
        return

    await entitlement_service.upsert_subscription(
        user_id=uuid.UUID(notes["user_id"]),
        razorpay_subscription_id=sub_entity["id"],
        status=status_value,
        current_period_end=datetime.fromtimestamp(sub_entity["current_end"], tz=timezone.utc),
    )


_SUBSCRIPTION_EVENT_STATUSES = {
    "subscription.activated": SubscriptionStatus.ACTIVE,
    "subscription.charged": SubscriptionStatus.ACTIVE,
    "subscription.cancelled": SubscriptionStatus.CANCELLED,
    "subscription.halted": SubscriptionStatus.PAST_DUE,
}


@router.post(
    "/webhooks/razorpay",
    summary="Razorpay webhook (server-to-server, not client-facing)",
    description=(
        "Verified via HMAC signature on the raw request body. Idempotent on "
        "`x-razorpay-event-id` — the only writer of Subscription.status and "
        "Wallet.credit_balance for purchases. Not meant to be called by API clients."
    ),
)
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: Annotated[str, Header()],
    x_razorpay_event_id: Annotated[str, Header()],
    db: Annotated[AsyncSession, Depends(get_db)],
    entitlement_service: Annotated[EntitlementService, Depends(get_entitlement_service)],
    razorpay_client: Annotated[RazorpayClient, Depends(get_razorpay_client)],
) -> dict[str, str]:
    raw_body = await request.body()
    if not razorpay_client.verify_webhook_signature(raw_body, x_razorpay_signature):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook signature")

    already_processed = await db.scalar(
        select(ProcessedWebhookEvent).where(ProcessedWebhookEvent.razorpay_event_id == x_razorpay_event_id)
    )
    if already_processed is not None:
        return {"status": "already_processed"}

    payload = json.loads(raw_body)
    event_type = payload["event"]

    if event_type == "payment.captured":
        await _handle_payment_captured(payload, entitlement_service)
    elif event_type in _SUBSCRIPTION_EVENT_STATUSES:
        await _handle_subscription_status_event(payload, entitlement_service, _SUBSCRIPTION_EVENT_STATUSES[event_type])
    # Unrecognized event types are recorded as processed (below) and
    # otherwise ignored — Razorpay sends many event types this service
    # doesn't act on.

    db.add(ProcessedWebhookEvent(razorpay_event_id=x_razorpay_event_id, event_type=event_type))
    try:
        await db.commit()
    except IntegrityError:
        # Two deliveries of the same event raced past the dedup check
        # above — the unique constraint on razorpay_event_id caught it.
        await db.rollback()

    return {"status": "processed"}
