from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Ella ORM models um indha Base la irundhu inherit pannanum."""


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class BaseModel(Base, TimestampMixin):
    """Abstract base: id + created_at + updated_at. Tables ku idhai use pannu."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
