from datetime import datetime, timezone

from sqlalchemy import DateTime, TypeDecorator
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UtcDateTime(TypeDecorator):
    """Time in UTC. SQLite and MySQL return times without a zone, and a browser would then
    read them as local time (5:30 hours wrong in India). This type adds the zone again."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return value.astimezone(timezone.utc) if value is not None and value.tzinfo else value

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


class Base(DeclarativeBase):
    """Declarative base class. Every ORM model inherits from it."""


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        UtcDateTime(), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        UtcDateTime(), default=_utcnow, onupdate=_utcnow
    )


class BaseModel(Base, TimestampMixin):
    """Abstract base model providing id, created_at and updated_at."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
