"""Accounts, services and devices for the administrator (M2-P06)."""
from datetime import timedelta

import pytest
import requests

from app.api.admin import get_check_llm, get_check_voice
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.main import app
from app.models import DeviceStatus, Enrollment, User
from app.services.health import TOO_OLD
from app.services.llm_client import LLMAuthError
from app.services.speech import SpeechUnavailable
from tests.conftest import PASSWORD, auth_header, login

GOOD = "Blue-River-27"


@pytest.fixture
def admin(tokens):
    return auth_header(tokens["admin"])


def user_id(email):
    with SessionLocal() as db:
        return db.query(User).filter_by(email=email).one().id


def by_kind(items):
    return {i["kind"]: i for i in items}


def test_only_the_administrator(client, tokens):
    calls = (("get", "/api/admin/users", None), ("post", "/api/admin/users", {}), ("patch", "/api/admin/users/1", {}), ("put", "/api/admin/users/1/password", {}),
             ("get", "/api/admin/system-status", None), ("post", "/api/admin/system-status/check", None))
    for method, path, body in calls:
        extra = {} if body is None else {"json": body}
        assert getattr(client, method)(path, **extra).status_code == 401
        for role in ("teacher", "student"):
            assert getattr(client, method)(path, headers=auth_header(tokens[role]), **extra).status_code == 403


def test_list_and_filters(client, admin):
    answer = client.get("/api/admin/users", headers=admin)
    data = answer.json()
    assert data["total"] == 4 and data["counts"] == {"teacher": 2, "student": 1, "admin": 1, "disabled": 0}
    assert "password" not in answer.text
    assert [u["name"] for u in client.get("/api/admin/users?role=teacher&limit=1&offset=1", headers=admin).json()["users"]] == ["Test Teacher"]
    assert client.get("/api/admin/users?search=STUDENT@", headers=admin).json()["total"] == 1
    assert client.get("/api/admin/users?search=%25", headers=admin).json()["total"] == 0         # % is a normal letter
    assert client.get("/api/admin/users?active=false", headers=admin).json()["total"] == 0


def test_create_account(client, admin):
    new = {"name": "Kavya R", "email": "Kavya@test.com", "password": GOOD, "role": "student"}
    assert client.post("/api/admin/users", json=new, headers=admin).status_code == 201
    assert login(client, "kavya@test.com", GOOD).status_code == 200
    assert client.post("/api/admin/users", json=new, headers=admin).status_code == 409
    for wrong in ({"role": "admin"}, {"password": "short"}, {"password": "learnx@12345"}, {"name": "   "}):
        assert client.post("/api/admin/users", json={**new, "email": "x@test.com", **wrong}, headers=admin).status_code == 422


def test_disable_signs_out_at_once(client, admin, tokens):
    path = f"/api/admin/users/{user_id('student@test.com')}"
    student = auth_header(tokens["student"])
    assert client.get("/api/auth/me", headers=student).status_code == 200
    assert client.patch(path, json={"is_active": False}, headers=admin).json()["is_active"] is False
    assert client.get("/api/auth/me", headers=student).status_code == 401
    assert login(client, "student@test.com").status_code == 403
    client.patch(path, json={"is_active": True}, headers=admin)
    assert login(client, "student@test.com").status_code == 200


def test_new_password(client, admin):
    path = f"/api/admin/users/{user_id('student@test.com')}/password"
    assert client.put(path, json={"password": "12345678901"}, headers=admin).status_code == 422
    assert client.put(path, json={"password": GOOD}, headers=admin).status_code == 204
    assert login(client, "student@test.com", PASSWORD).status_code == 401
    assert login(client, "student@test.com", GOOD).status_code == 200


def test_role_and_administrator_rules(client, admin, tokens):
    client.post("/api/teacher/courses", json={"course_name": "Networks"}, headers=auth_header(tokens["teacher"]))
    course = client.get("/api/teacher/courses", headers=auth_header(tokens["teacher"])).json()[0]["id"]
    teacher, other, student = (user_id(f"{n}@test.com") for n in ("teacher", "teacher2", "student"))
    assert client.patch(f"/api/admin/users/{teacher}", json={"role": "student"}, headers=admin).status_code == 409
    assert client.patch(f"/api/admin/users/{other}", json={"role": "student", "name": " Ravi K "}, headers=admin).json()["name"] == "Ravi K"
    with SessionLocal() as db:
        db.add(Enrollment(course_id=course, student_id=student))
        db.commit()
    assert client.patch(f"/api/admin/users/{student}", json={"role": "teacher"}, headers=admin).status_code == 409
    boss = user_id("admin@test.com")
    assert client.patch(f"/api/admin/users/{boss}", json={"is_active": False}, headers=admin).status_code == 409       # nobody is locked out
    assert client.put(f"/api/admin/users/{boss}/password", json={"password": GOOD}, headers=admin).status_code == 409
    assert client.patch("/api/admin/users/9999", json={}, headers=admin).status_code == 404


def test_quick_status_uses_no_online_service(client, admin, monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("the quick status went online"))
    services = by_kind(client.get("/api/admin/system-status", headers=admin).json()["services"])
    assert services["database"]["status"] == "ok" and services["ai"]["status"] == "off"
    assert services["voice"]["status"] == "off" and services["sheet"]["status"] == "off"


def test_full_check(client, admin, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_api_key", "secret-key-value")
    monkeypatch.setattr(get_settings(), "tts_enabled", True)

    def fails(error):
        def call(*_):
            raise error
        return call

    def check(ask, synth):
        app.dependency_overrides[get_check_llm] = lambda: ask
        app.dependency_overrides[get_check_voice] = lambda: synth
        try:
            answer = client.post("/api/admin/system-status/check", headers=admin)
        finally:
            app.dependency_overrides.clear()
        assert answer.status_code == 200 and "secret-key-value" not in answer.text
        services = by_kind(answer.json()["services"])
        return services["ai"]["status"], services["voice"]["status"]

    assert check(lambda m: "OK", lambda t, v: (b"mp3", [])) == ("ok", "ok")
    for error in (LLMAuthError("LLM error 401"), requests.ConnectionError("https://secret-key-value"), RuntimeError("secret-key-value"), KeyError("choices")):
        assert check(fails(error), fails(SpeechUnavailable("no"))) == ("problem", "problem")


def test_devices(client, admin, tokens):
    teacher = auth_header(tokens["teacher"])
    status = lambda: by_kind(client.get("/api/admin/system-status", headers=admin).json()["devices"])  # noqa: E731
    assert {d["status"] for d in status().values()} == {"unknown"} and len(status()) == 4
    assert client.put("/api/devices/camera", json={"working": True, "detail": "HD Webcam"}, headers=teacher).status_code == 204
    assert client.put("/api/devices/hologram_fan", json={"working": False}, headers=admin).status_code == 204
    assert status()["camera"]["message"] == "HD Webcam" and status()["hologram_fan"]["status"] == "problem"
    client.put("/api/devices/camera", json={"working": False, "detail": "No camera found"}, headers=teacher)
    assert status()["camera"]["status"] == "problem"
    with SessionLocal() as db:
        assert db.query(DeviceStatus).count() == 2
        db.query(DeviceStatus).filter_by(kind="camera").one().checked_at -= TOO_OLD + timedelta(minutes=1)
        db.commit()
    assert status()["camera"]["status"] == "unknown"
    assert client.put("/api/devices/toaster", json={"working": True}, headers=teacher).status_code == 422
    assert client.put("/api/devices/camera", json={"working": True}, headers=auth_header(tokens["student"])).status_code == 403
