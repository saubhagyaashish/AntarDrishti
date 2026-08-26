import uuid
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, Time
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base, utcnow


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profiles: Mapped[list["BirthProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class BirthProfile(Base):
    """A saved birth-data profile — self or a family member. Multiple
    profiles per account (PROJECT.md §4.1)."""

    __tablename__ = "birth_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    # Nullable because DPDP self-serve deletion (AccountDeletionService)
    # nulls these six columns out while keeping the row shell intact for
    # CreditTransaction/ReadingRequest FK integrity — not nullable in the
    # normal create-a-profile flow, which always supplies all of them.
    label: Mapped[str | None] = mapped_column(String(100), nullable=True)

    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    birth_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    birth_place_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship(back_populates="profiles")

    @property
    def birth_datetime_utc(self) -> datetime:
        """`birth_date`/`birth_time` are local wall-clock time in
        `timezone` — convert to the UTC instant the chart engine needs.
        Same conversion `ProfileService.create_birth_profile` does
        inline before this row exists; here it's a reusable property on
        an already-persisted row (e.g. for the reading generation job)."""
        local = datetime.combine(self.birth_date, self.birth_time, tzinfo=ZoneInfo(self.timezone))
        return local.astimezone(ZoneInfo("UTC"))
