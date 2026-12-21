from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# Fall back to SQLite if DATABASE_URL is empty.
DATABASE_URL = settings.database_url.strip() or "sqlite:///./dev.sqlite3"

_engine_args: dict = {"echo": settings.db_echo, "pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    # FastAPI handles requests in multiple threads, so SQLite needs this option.
    _engine_args["connect_args"] = {"check_same_thread": False}
else:
    # MySQL and other database servers: use a connection pool.
    _engine_args.update(
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_recycle=settings.db_pool_recycle,
    )

engine = create_engine(DATABASE_URL, **_engine_args)

if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _record):
        # SQLite ignores foreign keys unless asked; MySQL always enforces them.
        # Turning them on keeps development behaviour (ON DELETE CASCADE) the same.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: one database session per request, closed afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_connection() -> bool:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True
