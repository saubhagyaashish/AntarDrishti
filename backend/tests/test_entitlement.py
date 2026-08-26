import asyncio
import uuid
from datetime import date, datetime, time, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.services.entitlement.models import (
    DayPass,
    EntitlementSource,
    ActionStatus,
    Subscription,
    SubscriptionStatus,
    Wallet,
)
from app.services.entitlement.service import EntitlementService, InsufficientEntitlementError
from app.services.profile.models import BirthProfile, User
from app.services.reading_generation.topics import ReadingTopic

settings = get_settings()


async def _make_user(db: AsyncSession) -> uuid.UUID:
    user = User(email=f"{uuid.uuid4()}@example.com", hashed_password="unused")
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user.id


async def _make_birth_profile(db: AsyncSession, user_id: uuid.UUID) -> uuid.UUID:
    profile = BirthProfile(
        user_id=user_id,
        label="Self",
        birth_date=date(1990, 5, 15),
        birth_time=time(10, 30),
        birth_place_text="New Delhi, India",
        latitude=28.6139,
        longitude=77.2090,
        timezone="Asia/Kolkata",
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile.id


async def test_reserve_confirm_from_credit_wallet(db_session: AsyncSession):
    user_id = await _make_user(db_session)
    profile_id = await _make_birth_profile(db_session, user_id)
    service = EntitlementService(db_session, settings)
    await service.credit_wallet(user_id, amount=3)

    reading_request = await service.check_and_reserve(user_id, profile_id, ReadingTopic.GENERAL)
    assert reading_request.entitlement_source == EntitlementSource.CREDIT
    assert reading_request.status == ActionStatus.RESERVED

    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
    assert wallet.credit_balance == 2  # 3 - 1 (default reading_credit_cost)

    await service.confirm_success(reading_request.id)
    await db_session.refresh(reading_request)
    assert reading_request.status == ActionStatus.COMPLETED

    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
    assert wallet.credit_balance == 2  # confirm doesn't change balance, only records a CONSUME entry


async def test_reserve_refund_reimburses_wallet(db_session: AsyncSession):
    user_id = await _make_user(db_session)
    profile_id = await _make_birth_profile(db_session, user_id)
    service = EntitlementService(db_session, settings)
    await service.credit_wallet(user_id, amount=1)

    reading_request = await service.check_and_reserve(user_id, profile_id, ReadingTopic.GENERAL)
    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
    assert wallet.credit_balance == 0

    await service.refund_on_failure(reading_request.id)
    await db_session.refresh(reading_request)
    assert reading_request.status == ActionStatus.REFUNDED

    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
    assert wallet.credit_balance == 1


async def test_insufficient_credit_raises(db_session: AsyncSession):
    user_id = await _make_user(db_session)
    profile_id = await _make_birth_profile(db_session, user_id)
    service = EntitlementService(db_session, settings)

    with pytest.raises(InsufficientEntitlementError):
        await service.check_and_reserve(user_id, profile_id, ReadingTopic.GENERAL)


async def test_active_subscription_does_not_touch_wallet(db_session: AsyncSession):
    user_id = await _make_user(db_session)
    profile_id = await _make_birth_profile(db_session, user_id)
    db_session.add(
        Subscription(
            user_id=user_id,
            razorpay_subscription_id=f"sub_{uuid.uuid4()}",
            status=SubscriptionStatus.ACTIVE,
            current_period_end=datetime.now(timezone.utc) + timedelta(days=10),
        )
    )
    await db_session.commit()

    service = EntitlementService(db_session, settings)
    reading_request = await service.check_and_reserve(user_id, profile_id, ReadingTopic.CAREER)
    assert reading_request.entitlement_source == EntitlementSource.SUBSCRIPTION
    assert reading_request.topic == ReadingTopic.CAREER

    # No wallet was ever created for this user — subscription path never
    # touches it.
    wallet = await db_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
    assert wallet is None


async def test_day_pass_period_cap_enforced(db_session: AsyncSession):
    user_id = await _make_user(db_session)
    profile_id = await _make_birth_profile(db_session, user_id)
    db_session.add(
        DayPass(
            user_id=user_id,
            starts_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
            razorpay_payment_id="pay_test",
        )
    )
    await db_session.commit()

    service = EntitlementService(db_session, settings)
    cap = settings.entitlement.max_actions_per_period
    for _ in range(cap):
        reading_request = await service.check_and_reserve(user_id, profile_id, ReadingTopic.GENERAL)
        assert reading_request.entitlement_source == EntitlementSource.DAY_PASS

    with pytest.raises(InsufficientEntitlementError):
        await service.check_and_reserve(user_id, profile_id, ReadingTopic.GENERAL)


async def test_concurrent_reservations_cannot_double_spend(db_session_factory: async_sessionmaker[AsyncSession]):
    """The hard gate for Phase 3: row-level locking must prevent two
    concurrent requests from both successfully reserving the same single
    credit. Each task gets its own independent DB session/connection —
    exactly like two real concurrent HTTP requests would — hitting the
    same wallet row in the same real Postgres instance.
    """
    async with db_session_factory() as setup_session:
        user_id = await _make_user(setup_session)
        profile_id = await _make_birth_profile(setup_session, user_id)
        service = EntitlementService(setup_session, settings)
        await service.credit_wallet(user_id, amount=1)

    async def attempt_reserve() -> bool:
        async with db_session_factory() as session:
            service = EntitlementService(session, settings)
            try:
                await service.check_and_reserve(user_id, profile_id, ReadingTopic.GENERAL)
                return True
            except InsufficientEntitlementError:
                return False

    results = await asyncio.gather(*(attempt_reserve() for _ in range(10)))

    assert sum(results) == 1, f"expected exactly 1 successful reservation out of 10 concurrent attempts, got {sum(results)}"

    async with db_session_factory() as check_session:
        wallet = await check_session.scalar(select(Wallet).where(Wallet.user_id == user_id))
        assert wallet.credit_balance == 0
