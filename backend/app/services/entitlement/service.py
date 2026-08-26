"""Reserve -> run -> confirm/refund (PROJECT.md §4.6), generalized across
three action types (readings, OCR scans, palm analyses) that share the
exact same transaction shape and only differ in table/cap/cost.

Priority order for every `check_and_reserve*` method: active
subscription, then active day pass, then credit wallet. If a user has
an active subscription or day pass but has hit that action type's period
cap, this deliberately does NOT fall through to spending their wallet
credits — silently charging a subscriber's wallet because they hit a
rate limit would be a surprising, unwanted charge.

Each action type has its own independent rolling-24h cap (readings vs.
OCR vs. palm), not a cap shared across types — a vision-extraction call
is much cheaper than a full narrative generation, so sharing a budget
across them would be cost-inappropriate. Within a single action type,
the cap is still shared across all three entitlement sources (not
tracked separately per source) — the simplest design, and the most
conservative against a user stacking subscription + day pass + credits
to multiply the cap for that one action type.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.entitlement.models import (
    ActionStatus,
    CreditTransaction,
    CreditTransactionType,
    DayPass,
    EntitlementSource,
    OcrRequest,
    PalmAnalysisRequest,
    ReadingRequest,
    Subscription,
    SubscriptionStatus,
    Wallet,
)
from app.services.reading_generation.prompts import CURRENT_NARRATIVE_PROMPT_VERSION
from app.services.reading_generation.topics import ReadingTopic

_log = get_logger(__name__)

ActionRow = TypeVar("ActionRow", ReadingRequest, OcrRequest, PalmAnalysisRequest)

# Which CreditTransaction FK field corresponds to each action row type —
# see CreditTransaction's docstring for why these are separate nullable
# FKs rather than one polymorphic reference.
_CREDIT_TRANSACTION_FK_FIELD: dict[type, str] = {
    ReadingRequest: "reading_request_id",
    OcrRequest: "ocr_request_id",
    PalmAnalysisRequest: "palm_analysis_request_id",
}


class InsufficientEntitlementError(Exception):
    pass


class EntitlementService:
    def __init__(self, db: AsyncSession, settings: Settings):
        self._db = db
        self._settings = settings

    # ------------------------------------------------------------------
    # Shared building blocks
    # ------------------------------------------------------------------

    async def _actions_used_in_current_period(self, model: type[ActionRow], user_id: uuid.UUID, since: datetime) -> int:
        count = await self._db.scalar(
            select(func.count()).select_from(model).where(model.user_id == user_id, model.created_at >= since)
        )
        return count or 0

    async def _active_subscription(self, user_id: uuid.UUID) -> Subscription | None:
        now = datetime.now(timezone.utc)
        return await self._db.scalar(
            select(Subscription)
            .where(
                Subscription.user_id == user_id,
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.current_period_end > now,
            )
            .order_by(Subscription.current_period_end.desc())
        )

    async def _active_day_pass(self, user_id: uuid.UUID) -> DayPass | None:
        now = datetime.now(timezone.utc)
        return await self._db.scalar(
            select(DayPass)
            .where(DayPass.user_id == user_id, DayPass.expires_at > now)
            .order_by(DayPass.expires_at.desc())
        )

    async def _generic_check_and_reserve(
        self, model: type[ActionRow], user_id: uuid.UUID, cap: int, cost: int, extra_fields: dict
    ) -> ActionRow:
        # TEMPORARY dev bypass: in development, disable all payment/entitlement
        # gating — reserve every action as if subscription-backed (cost 0, no
        # wallet touch) so the full reading/OCR/palm pipeline runs locally
        # without a day pass or credits. Production still enforces the real
        # reserve -> run -> confirm/refund gate below. Remove this block once
        # local payment testing is wired up.
        if self._settings.core.environment == "development":
            _log.info("entitlement_dev_bypass", action=model.__tablename__)
            return await self._reserve_without_wallet(model, user_id, EntitlementSource.SUBSCRIPTION, extra_fields)

        period_start = datetime.now(timezone.utc) - timedelta(hours=self._settings.entitlement.day_pass_duration_hours)

        subscription = await self._active_subscription(user_id)
        if subscription is not None:
            if await self._actions_used_in_current_period(model, user_id, period_start) >= cap:
                raise InsufficientEntitlementError(f"subscription period cap reached for {model.__tablename__}")
            return await self._reserve_without_wallet(model, user_id, EntitlementSource.SUBSCRIPTION, extra_fields)

        day_pass = await self._active_day_pass(user_id)
        if day_pass is not None:
            if await self._actions_used_in_current_period(model, user_id, period_start) >= cap:
                raise InsufficientEntitlementError(f"day pass period cap reached for {model.__tablename__}")
            return await self._reserve_without_wallet(model, user_id, EntitlementSource.DAY_PASS, extra_fields)

        return await self._reserve_from_wallet(model, user_id, cost, extra_fields)

    async def _reserve_without_wallet(
        self, model: type[ActionRow], user_id: uuid.UUID, source: EntitlementSource, extra_fields: dict
    ) -> ActionRow:
        row = model(user_id=user_id, entitlement_source=source, status=ActionStatus.RESERVED, credit_cost=0, **extra_fields)
        self._db.add(row)
        await self._db.commit()
        await self._db.refresh(row)
        return row

    async def _reserve_from_wallet(
        self, model: type[ActionRow], user_id: uuid.UUID, cost: int, extra_fields: dict
    ) -> ActionRow:
        wallet = await self._db.scalar(select(Wallet).where(Wallet.user_id == user_id).with_for_update())
        if wallet is None or wallet.credit_balance < cost:
            raise InsufficientEntitlementError("no active subscription, day pass, or sufficient credit balance")

        wallet.credit_balance -= cost
        row = model(
            user_id=user_id, entitlement_source=EntitlementSource.CREDIT, status=ActionStatus.RESERVED,
            credit_cost=cost, **extra_fields,
        )
        self._db.add(row)
        await self._db.flush()  # assigns row.id for the FK below

        self._db.add(
            CreditTransaction(
                wallet_id=wallet.id,
                transaction_type=CreditTransactionType.RESERVE,
                amount=-cost,
                **{_CREDIT_TRANSACTION_FK_FIELD[model]: row.id},
            )
        )
        await self._db.commit()
        await self._db.refresh(row)
        return row

    async def _generic_confirm_success(self, model: type[ActionRow], request_id: uuid.UUID) -> None:
        row = await self._db.get(model, request_id)
        if row is None:
            raise ValueError(f"no such {model.__name__}: {request_id}")

        row.status = ActionStatus.COMPLETED
        if row.entitlement_source == EntitlementSource.CREDIT:
            wallet = await self._db.scalar(select(Wallet).where(Wallet.user_id == row.user_id))
            self._db.add(
                CreditTransaction(
                    wallet_id=wallet.id,
                    transaction_type=CreditTransactionType.CONSUME,
                    amount=0,
                    **{_CREDIT_TRANSACTION_FK_FIELD[model]: row.id},
                )
            )
        await self._db.commit()

    async def _generic_refund_on_failure(self, model: type[ActionRow], request_id: uuid.UUID) -> None:
        row = await self._db.get(model, request_id)
        if row is None:
            raise ValueError(f"no such {model.__name__}: {request_id}")

        if row.entitlement_source == EntitlementSource.CREDIT:
            wallet = await self._db.scalar(select(Wallet).where(Wallet.user_id == row.user_id).with_for_update())
            wallet.credit_balance += row.credit_cost
            self._db.add(
                CreditTransaction(
                    wallet_id=wallet.id,
                    transaction_type=CreditTransactionType.REFUND,
                    amount=row.credit_cost,
                    **{_CREDIT_TRANSACTION_FK_FIELD[model]: row.id},
                )
            )
            row.status = ActionStatus.REFUNDED
        else:
            # Subscription/day-pass attempts still count against the
            # period cap even on failure — see module docstring.
            row.status = ActionStatus.FAILED
        await self._db.commit()

    # ------------------------------------------------------------------
    # Reading Generation (Phase 4)
    # ------------------------------------------------------------------

    async def check_and_reserve(
        self, user_id: uuid.UUID, birth_profile_id: uuid.UUID, topic: ReadingTopic
    ) -> ReadingRequest:
        narrative_model = (
            self._settings.llm.ollama_narrative_model
            if self._settings.llm.narrative_provider == "ollama"
            else self._settings.llm.anthropic_narrative_model
        )
        extra_fields = {
            "birth_profile_id": birth_profile_id,
            "topic": topic,
            "prompt_version": CURRENT_NARRATIVE_PROMPT_VERSION,
            "narrative_provider": self._settings.llm.narrative_provider,
            "narrative_model": narrative_model,
        }
        return await self._generic_check_and_reserve(
            ReadingRequest,
            user_id,
            cap=self._settings.entitlement.max_actions_per_period,
            cost=self._settings.entitlement.reading_credit_cost,
            extra_fields=extra_fields,
        )

    async def confirm_success(self, reading_request_id: uuid.UUID) -> None:
        await self._generic_confirm_success(ReadingRequest, reading_request_id)

    async def refund_on_failure(self, reading_request_id: uuid.UUID) -> None:
        await self._generic_refund_on_failure(ReadingRequest, reading_request_id)

    # ------------------------------------------------------------------
    # OCR/Ingestion (Phase 5)
    # ------------------------------------------------------------------

    async def check_and_reserve_ocr(self, user_id: uuid.UUID, image_object_key: str) -> OcrRequest:
        return await self._generic_check_and_reserve(
            OcrRequest,
            user_id,
            cap=self._settings.entitlement.max_ocr_actions_per_period,
            cost=self._settings.entitlement.ocr_credit_cost,
            extra_fields={"image_object_key": image_object_key},
        )

    async def confirm_success_ocr(self, ocr_request_id: uuid.UUID) -> None:
        await self._generic_confirm_success(OcrRequest, ocr_request_id)

    async def refund_ocr_on_failure(self, ocr_request_id: uuid.UUID) -> None:
        await self._generic_refund_on_failure(OcrRequest, ocr_request_id)

    # ------------------------------------------------------------------
    # Palm Analysis (Phase 5)
    # ------------------------------------------------------------------

    async def check_and_reserve_palm(
        self, user_id: uuid.UUID, birth_profile_id: uuid.UUID, image_object_key: str
    ) -> PalmAnalysisRequest:
        return await self._generic_check_and_reserve(
            PalmAnalysisRequest,
            user_id,
            cap=self._settings.entitlement.max_palm_actions_per_period,
            cost=self._settings.entitlement.palm_analysis_credit_cost,
            extra_fields={"birth_profile_id": birth_profile_id, "image_object_key": image_object_key},
        )

    async def confirm_success_palm(self, palm_request_id: uuid.UUID) -> None:
        await self._generic_confirm_success(PalmAnalysisRequest, palm_request_id)

    async def refund_palm_on_failure(self, palm_request_id: uuid.UUID) -> None:
        await self._generic_refund_on_failure(PalmAnalysisRequest, palm_request_id)

    # ------------------------------------------------------------------
    # Wallet / subscription / day-pass management (payment webhook only)
    # ------------------------------------------------------------------

    async def credit_wallet(self, user_id: uuid.UUID, amount: int) -> Wallet:
        """Only called by the payment webhook handler after a verified
        purchase — never from a route handler directly."""
        wallet = await self._db.scalar(select(Wallet).where(Wallet.user_id == user_id).with_for_update())
        if wallet is None:
            wallet = Wallet(user_id=user_id, credit_balance=0)
            self._db.add(wallet)
            await self._db.flush()

        wallet.credit_balance += amount
        self._db.add(CreditTransaction(wallet_id=wallet.id, transaction_type=CreditTransactionType.PURCHASE, amount=amount))
        await self._db.commit()
        await self._db.refresh(wallet)
        return wallet

    async def grant_day_pass(self, user_id: uuid.UUID, razorpay_payment_id: str) -> DayPass:
        now = datetime.now(timezone.utc)
        day_pass = DayPass(
            user_id=user_id,
            starts_at=now,
            expires_at=now + timedelta(hours=self._settings.entitlement.day_pass_duration_hours),
            razorpay_payment_id=razorpay_payment_id,
        )
        self._db.add(day_pass)
        await self._db.commit()
        await self._db.refresh(day_pass)
        return day_pass

    async def upsert_subscription(
        self, user_id: uuid.UUID, razorpay_subscription_id: str, status: SubscriptionStatus, current_period_end: datetime
    ) -> Subscription:
        subscription = await self._db.scalar(
            select(Subscription).where(Subscription.razorpay_subscription_id == razorpay_subscription_id)
        )
        if subscription is None:
            subscription = Subscription(
                user_id=user_id,
                razorpay_subscription_id=razorpay_subscription_id,
                status=status,
                current_period_end=current_period_end,
            )
            self._db.add(subscription)
        else:
            subscription.status = status
            subscription.current_period_end = current_period_end

        await self._db.commit()
        await self._db.refresh(subscription)
        return subscription
