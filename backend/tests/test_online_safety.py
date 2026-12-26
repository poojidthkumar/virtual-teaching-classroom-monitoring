"""Settings and limits that keep the online server safe."""
import json

import pytest

from app.core.config import Settings
from app.core.login_limit import MAX_PER_ACCOUNT, MAX_PER_ADDRESS, WINDOW_SECONDS, LoginLimit
from app.db.session import SessionLocal
from app.models import Lesson, LessonApproval, Topic
from app.models.user import User
from app.scripts import manage_user
from app.scripts.prepare_voices import prepare
from app.services.speech import SpeechUnavailable
from tests.conftest import PASSWORD, auth_header, login, register


def online(**values) -> Settings:
    return Settings(_env_file=None, **{"app_env": "production", "debug": False, "secret_key": "x" * 43, **values})


def test_online_server_refuses_unsafe_settings():
    online().check_online()
    for unsafe in ({"secret_key": "change_me"}, {"secret_key": "short"}, {"debug": True}):
        with pytest.raises(RuntimeError):
            online(**unsafe).check_online()
    Settings(_env_file=None, app_env="development", secret_key="change_me", debug=True).check_online()


def test_registration_is_closed_online(client, monkeypatch):
    assert not online().registration_open and online(allow_registration=True).registration_open
    monkeypatch.setattr("app.api.auth.get_settings", online)
    assert register(client, "Stranger", "stranger@test.com", "teacher").status_code == 403


def test_password_guessing_is_stopped(client):
    register(client, "Asha", "asha@test.com", "student")
    register(client, "Bala", "bala@test.com", "student")
    for _ in range(MAX_PER_ACCOUNT):
        assert login(client, "asha@test.com", "Wrong#12345").status_code == 401
    blocked = login(client, "ASHA@test.com", PASSWORD)                 # even the right password waits
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0
    assert "Try again in 15 minutes" in blocked.json()["detail"]
    assert login(client, "bala@test.com", PASSWORD).status_code == 200


def test_limit_ends_and_success_clears_it():
    now = [0.0]
    limit = LoginLimit(clock=lambda: now[0])
    for _ in range(MAX_PER_ACCOUNT):
        limit.failed("a", "1")
    assert limit.wait_seconds("a", "2") and not limit.wait_seconds("b", "1")
    now[0] = WINDOW_SECONDS
    assert limit.wait_seconds("a", "1") == 0
    limit.failed("a", "1")
    limit.succeeded("a")
    for n in range(MAX_PER_ADDRESS):
        limit.failed(f"user{n}", "9")
    assert limit.wait_seconds("new", "9") and not limit.wait_seconds("a", "1")


def test_browser_protection_headers(client):
    page = client.get("/ui/student/login-ui/").headers
    assert "script-src 'self'" in page["content-security-policy"] and page["x-frame-options"] == "DENY"
    assert client.get("/api/auth/me").headers["cache-control"] == "no-store"
    assert "content-security-policy" not in client.get("/docs").headers


def test_manage_user(client):
    with SessionLocal() as db:
        manage_user.create(db, "New Teacher", "New@Test.com", "Blue-River-42", "teacher")
        assert login(client, "new@test.com", "Blue-River-42").status_code == 200
        manage_user.set_password(db, "new@test.com", "Green-Hill-77")
        assert login(client, "new@test.com", "Green-Hill-77").status_code == 200
        manage_user.set_active(db, "new@test.com", False)
        assert login(client, "new@test.com", "Green-Hill-77").status_code == 403
        for weak in ("short", "LearnX@12345", "password12345"):
            with pytest.raises(ValueError):
                manage_user.create(db, "Weak", "weak@test.com", weak, "student")
        with pytest.raises(ValueError):
            manage_user.set_password(db, "nobody@test.com", "Green-Hill-77")
        assert db.query(User).filter_by(email="weak@test.com").count() == 0


def test_voices_are_prepared_once(client, tokens):
    course = client.post("/api/teacher/courses", json={"course_name": "OS"}, headers=auth_header(tokens["teacher"])).json()["id"]
    calls = []

    def synth(text, voice):
        calls.append(voice)
        if len(calls) == 2:
            raise SpeechUnavailable("busy")
        return b"mp3", [(0, text.split()[0])]
    with SessionLocal() as db:
        for state in ("approved", "draft"):
            row = Lesson(topic=Topic(course_id=course, unit_name="U", topic_name=state), lesson_title=f"Voices {state}",
                         lesson_content=json.dumps({"spoken_script": f"Only {state} voices speak here."}))
            row.approval = LessonApproval(teacher_id=1, status=state)
            db.add(row)
        db.commit()
        first = prepare(db, ["en"], ["male"], synth, pause=lambda _: None)
        again = prepare(db, ["en"], ["male"], synth, pause=lambda _: None)
        done = len(calls)
        assert first[1] == 1 and again == (1, 0)                    # only the failed one is made again
        assert prepare(db, ["en"], ["male"], synth, pause=lambda _: None) == (0, 0) and len(calls) == done


def test_go_online_is_never_open_to_everybody(monkeypatch, capsys):
    from app.scripts import go_online
    assert go_online.check_emails(["Guide@Gmail.com"]) == ["guide@gmail.com"]
    for pattern in ("*@gmail.com", "guide*@gmail.com", "?@gmail.com", "@gmail.com", "guide"):
        with pytest.raises(ValueError):
            go_online.check_emails([pattern])
        assert go_online.main([pattern]) == 1
    with pytest.raises(SystemExit):
        go_online.main([])                                     # no email, no address
    command = go_online.tunnel_command("cloudflared", 8000, ["a@b.com", "c@d.com"])
    assert command[-4:] == ["--allowed-mail", "a@b.com", "--allowed-mail", "c@d.com"]
    env = go_online.safe_environment({"SECRET_KEY": "change_me", "DEBUG": "true"})
    online(secret_key=env["SECRET_KEY"], debug=env["DEBUG"]).check_online()
    assert go_online.version_of("cloudflared version 2026.9.2 (built)") < go_online.MIN_CLOUDFLARED
    monkeypatch.setattr("shutil.which", lambda _: None)
    assert go_online.main(["a@b.com"]) == 1 and "not installed" in capsys.readouterr().out


def test_window_for_starting_without_a_terminal():
    pytest.importorskip("tkinter")
    from app.scripts import online_window
    assert online_window.split_emails("a@b.com, c@d.com\n a@b.com;") == ["a@b.com", "c@d.com"]
    assert online_window.public_address("INF |  https://blue-river.trycloudflare.com  |") == "https://blue-river.trycloudflare.com"
    assert online_window.public_address("Requesting https://api.trycloudflare.com...") is None
