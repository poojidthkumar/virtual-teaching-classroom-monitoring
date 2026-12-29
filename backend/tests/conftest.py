"""Shared test setup (M1-P08).

The tests run against a temporary SQLite database, never the developer's
dev.sqlite3, and every test starts with empty tables.
"""
import os
import tempfile
from pathlib import Path

# These must be set before the application is imported.
_TEST_DB = Path(tempfile.mkdtemp(prefix="vtcm-tests-")) / "test.sqlite3"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["APP_ENV"] = "development"
os.environ["LOG_LEVEL"] = "WARNING"
os.environ["LOG_FILE"] = ""
os.environ["ALLOWED_ORIGINS"] = "http://localhost:5500"
os.environ["TTS_ENABLED"] = "false"  # tests never call the online voice service
os.environ["SPEECH_DIR"] = str(_TEST_DB.parent / "speech")
os.environ["COVER_DIR"] = str(_TEST_DB.parent / "covers")
os.environ["VIDEO_DIR"] = str(_TEST_DB.parent / "videos")
os.environ["LOGBOOK_SHEET_URL"] = ""  # tests never write to a Google Sheet
os.environ["LLM_API_KEY"] = ""  # tests never call a real LLM; generation tests use a fake

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.login_limit import login_limit  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.services.llm_client import forget_limits  # noqa: E402
from app.services.translation_queue import translations  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User  # noqa: E402
from app.scripts.create_admin import create_admin_user  # noqa: E402

PASSWORD = "Strong#123"
ADMIN_PASSWORD = "Admin#12345"


@pytest.fixture(autouse=True)
def fresh_database():
    login_limit.reset()
    translations.reset()
    forget_limits()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def register(client, name: str, email: str, role: str, password: str = PASSWORD):
    return client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )


def login(client, email: str, password: str = PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def token_for(client, email: str, password: str = PASSWORD) -> str:
    response = login(client, email, password)
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def deactivate(email: str) -> None:
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=email).one()
        user.is_active = False
        db.commit()


@pytest.fixture
def tokens(client) -> dict:
    """One logged-in user per role: teacher, second teacher, student and admin."""
    assert register(client, "Test Teacher", "teacher@test.com", "teacher").status_code == 201
    assert register(client, "Other Teacher", "teacher2@test.com", "teacher").status_code == 201
    assert register(client, "Test Student", "student@test.com", "student").status_code == 201
    with SessionLocal() as db:
        create_admin_user(db, "Site Admin", "admin@test.com", ADMIN_PASSWORD)
    return {
        "teacher": token_for(client, "teacher@test.com"),
        "teacher2": token_for(client, "teacher2@test.com"),
        "student": token_for(client, "student@test.com"),
        "admin": token_for(client, "admin@test.com", ADMIN_PASSWORD),
    }
