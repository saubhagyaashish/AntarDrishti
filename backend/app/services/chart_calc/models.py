from datetime import datetime

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, utcnow


class ChartCache(Base):
    """Compute once, cache forever (PROJECT.md principle 4). Keyed on a
    hash of every input that affects the output — same birth data +
    same method choices always resolves to the same row."""

    __tablename__ = "chart_cache"

    cache_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    chart_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
