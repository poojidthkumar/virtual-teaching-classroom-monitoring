from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# .env la DATABASE_URL blank ah irundhaalum SQLite use aagum
DATABASE_URL = settings.database_url.strip() or "sqlite:///./dev.sqlite3"

_engine_args: dict = {"echo": settings.db_echo, "pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    # FastAPI multiple threads la odum, adhunaala idhu venum
    _engine_args["connect_args"] = {"check_same_thread": False}
else:
    # MySQL etc: connection pool
    _engine_args.update(
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle=settings.db_pool_recycle,
    )

engine = create_engine(DATABASE_URL, **_engine_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: ovvoru request ku oru session, mudinja close."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_connection() -> bool:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True
