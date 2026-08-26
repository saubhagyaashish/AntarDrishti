import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow
from app.services.reading_generation.topics import ReadingTopic


class EntitlementSource(StrEnum):
    SUBSCRIPTION = "subscription"
    DAY_PASS = "day_pass"
    CREDIT = "credit"


class ActionStatus(StrEnum):
    RESERVED = "reserved"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class CreditTransactionType(StrEnum):
    PURCHASE = "purchase"
    RESERVE = "reserve"
    CONSUME = "consume"
    REFUND = "refund"


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    PAST_DUE = "past_due"


class Wallet(Base):
    """One row per user. `credit_balance` is only ever written by
    EntitlementService (reserve/refund, under a row lock) or the
    payment webhook handler (purchase) — never directly by a route
    handler, per PROJECT.md principle 2."""

    __tablename__ = "wallets"
    __table_args__ = (CheckConstraint("credit_balance >= 0", name="wallet_credit_balance_non_negative"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False, index=True)
    credit_balance: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CreditTransaction(Base):
    """Immutable ledger — never updated after insert, only appended to.

    At most one of `reading_request_id`/`ocr_request_id`/
    `palm_analysis_request_id` is set per row, depending on which action
    type the transaction belongs to — separate nullable FKs rather than
    a single polymorphic reference, so each still gets real DB-level
    referential integrity."""

    __tablename__ = "credit_transactions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    wallet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("wallets.id"), nullable=False, index=True)
    transaction_type: Mapped[CreditTransactionType] = mapped_column(String(20), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    reading_request_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("reading_requests.id"), nullable=True, index=True
    )
    ocr_request_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("ocr_requests.id"), nullable=True, index=True)
    palm_analysis_request_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("palm_analysis_requests.id"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DayPass(Base):
    __tablename__ = "day_passes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    razorpay_payment_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Subscription(Base):
    """1:many with User — a cancelled/expired subscription's row is kept
    for history rather than overwritten; only the most recent ACTIVE row
    (if any) grants entitlement."""

    __tablename__ = "subscriptions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    razorpay_subscription_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    status: Mapped[SubscriptionStatus] = mapped_column(String(20), nullable=False)
    current_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ReadingRequest(Base):
    """One row per attempted reading — tracks its own lifecycle so a
    pipeline failure can be safely refunded (credit path) or simply
    marked failed (subscription/day-pass path, where the attempt still
    counts against the period's soft cap — see EntitlementService).

    `prompt_version` + `narrative_provider`/`narrative_model` are an
    audit trail: which exact prompt template and which model actually
    generated this reading, so old readings stay explainable/
    reproducible after prompts or the configured provider change."""

    __tablename__ = "reading_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    birth_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("birth_profiles.id"), nullable=False, index=True)
    topic: Mapped[ReadingTopic] = mapped_column(String(20), nullable=False)
    entitlement_source: Mapped[EntitlementSource] = mapped_column(String(20), nullable=False)
    status: Mapped[ActionStatus] = mapped_column(String(20), nullable=False)
    credit_cost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)
    narrative_provider: Mapped[str] = mapped_column(String(20), nullable=False)
    narrative_model: Mapped[str] = mapped_column(String(50), nullable=False)
    generated_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class OcrRequest(Base):
    """One row per attempted kundali-screenshot scan. No
    `birth_profile_id` — OCR runs *before* a profile exists; its job is
    to populate a new one. Separate cap/cost from `ReadingRequest`
    (EntitlementConfig.max_ocr_actions_per_period) — a vision-extraction
    call is much cheaper than a full narrative reading."""

    __tablename__ = "ocr_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    entitlement_source: Mapped[EntitlementSource] = mapped_column(String(20), nullable=False)
    status: Mapped[ActionStatus] = mapped_column(String(20), nullable=False)
    credit_cost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    image_object_key: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PalmAnalysisRequest(Base):
    """One row per attempted palm-photo analysis. Ties to an existing
    `BirthProfile`, unlike `OcrRequest`. Separate cap/cost from
    `ReadingRequest` (EntitlementConfig.max_palm_actions_per_period)."""

    __tablename__ = "palm_analysis_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    birth_profile_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("birth_profiles.id"), nullable=False, index=True)
    entitlement_source: Mapped[EntitlementSource] = mapped_column(String(20), nullable=False)
    status: Mapped[ActionStatus] = mapped_column(String(20), nullable=False)
    credit_cost: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    image_object_key: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_features: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
