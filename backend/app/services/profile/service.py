import uuid
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.services.chart_calc.cache import ChartCacheStore, compute_cache_key
from app.services.chart_calc.engine import compute_chart
from app.services.chart_calc.schemas import ChartResult
from app.services.profile.auth import hash_password, verify_password
from app.services.profile.geocoding import geocode_place, lookup_timezone
from app.services.profile.models import BirthProfile, User
from app.services.profile.schemas import BirthProfileResponse, ChartSummary


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class ProfileService:
    def __init__(self, db: AsyncSession, redis: Redis, settings: Settings):
        self._db = db
        self._redis = redis
        self._settings = settings

    async def signup(self, email: str, password: str) -> User:
        existing = await self._db.scalar(select(User).where(User.email == email))
        if existing is not None:
            raise EmailAlreadyRegisteredError(email)

        user = User(email=email, hashed_password=hash_password(password))
        self._db.add(user)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def authenticate(self, email: str, password: str) -> User:
        user = await self._db.scalar(select(User).where(User.email == email))
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError(email)
        return user

    async def get_user(self, user_id: uuid.UUID) -> User | None:
        return await self._db.get(User, user_id)

    async def create_birth_profile(
        self, user_id: uuid.UUID, label: str, birth_date: date, birth_time: time, birth_place_text: str
    ) -> BirthProfileResponse:
        geocode_result = await geocode_place(birth_place_text, self._settings)
        timezone_name = lookup_timezone(geocode_result.latitude, geocode_result.longitude)

        local_birth_datetime = datetime.combine(birth_date, birth_time, tzinfo=ZoneInfo(timezone_name))
        birth_datetime_utc = local_birth_datetime.astimezone(ZoneInfo("UTC"))

        profile = BirthProfile(
            user_id=user_id,
            label=label,
            birth_date=birth_date,
            birth_time=birth_time,
            birth_place_text=geocode_result.formatted_address,
            latitude=geocode_result.latitude,
            longitude=geocode_result.longitude,
            timezone=timezone_name,
        )
        self._db.add(profile)
        await self._db.commit()
        await self._db.refresh(profile)

        chart_store = ChartCacheStore(self._db, self._redis)
        cache_key = compute_cache_key(
            birth_datetime_utc,
            geocode_result.latitude,
            geocode_result.longitude,
            self._settings.chart.ayanamsha_method,
            self._settings.chart.house_system,
        )
        chart = await chart_store.get_or_compute(
            cache_key, lambda: compute_chart(birth_datetime_utc, geocode_result.latitude, geocode_result.longitude)
        )

        moon_sign = next(p.sign for p in chart.planets if p.body == "moon")
        return BirthProfileResponse(
            id=profile.id,
            label=profile.label,
            birth_date=profile.birth_date,
            birth_time=profile.birth_time,
            birth_place_text=profile.birth_place_text,
            latitude=profile.latitude,
            longitude=profile.longitude,
            timezone=profile.timezone,
            created_at=profile.created_at,
            chart_summary=ChartSummary(ascendant_sign=chart.ascendant.sign, moon_sign=moon_sign),
        )

    async def list_birth_profiles(self, user_id: uuid.UUID) -> list[BirthProfile]:
        result = await self._db.scalars(select(BirthProfile).where(BirthProfile.user_id == user_id))
        return list(result)

    async def get_chart(self, user_id: uuid.UUID, profile_id: uuid.UUID) -> ChartResult | None:
        """Refetches the same cache entry `create_birth_profile` already
        populated — same cache key inputs, so this is always a cache hit
        in practice, never a recompute (PROJECT.md principle 4)."""
        profile = await self._db.get(BirthProfile, profile_id)
        if profile is None or profile.user_id != user_id or profile.birth_date is None:
            # `birth_date is None` covers a DPDP-anonymized profile
            # (account_deletion.py nulls the birth-data columns but keeps
            # the row for FK integrity) — nothing left to compute from.
            return None

        chart_store = ChartCacheStore(self._db, self._redis)
        cache_key = compute_cache_key(
            profile.birth_datetime_utc,
            profile.latitude,
            profile.longitude,
            self._settings.chart.ayanamsha_method,
            self._settings.chart.house_system,
        )
        return await chart_store.get_or_compute(
            cache_key, lambda: compute_chart(profile.birth_datetime_utc, profile.latitude, profile.longitude)
        )
