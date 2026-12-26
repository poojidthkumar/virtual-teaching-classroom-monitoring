"""Classroom sessions, events API and reports (M2-G06)."""
from datetime import datetime, timedelta, timezone

import pytest

from app.api.monitoring import SILENT
from app.db.session import SessionLocal
from app.models import ClassroomEvent, ClassroomSession, Lesson, Question, Topic, User
from tests.conftest import auth_header


def now(minutes=0):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()


@pytest.fixture
def room(client, tokens):
    h = auth_header(tokens["teacher"])
    course = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    with SessionLocal() as db:
        topic = Topic(course_id=course, unit_name="Unit 1", topic_name="Scheduling")
        db.add(topic)
        db.flush()
        lesson = Lesson(topic_id=topic.id, lesson_title="CPU Scheduling", lesson_content="Text")
        db.add(lesson)
        db.commit()
        lesson_id = lesson.id
    session = client.post("/api/sessions", json={"course_id": course, "lesson_id": lesson_id}, headers=h).json()
    return {"t": h, "other": auth_header(tokens["teacher2"]), "admin": auth_header(tokens["admin"]),
            "s": auth_header(tokens["student"]), "course": course, "lesson": lesson_id, "id": session["id"]}


def event(room, kind="hand_raise", **more):
    return {"session_id": room["id"], "event_type": kind, "event_time": now(), "confidence": 0.91, **more}


def test_events_reach_live_view_and_report(client, room):
    assert client.post("/api/events", json=event(room), headers=room["t"]).json() == {"saved": 1}
    # session_id is a text in shared/event-schema.json
    batch = [event(room, "speaking", session_id=str(room["id"])), event(room, "mobile_phone", details="Seat 3"), event(room)]
    assert client.post("/api/events", json=batch, headers=room["t"]).status_code == 201
    live = client.get("/api/events/live", headers=room["t"]).json()
    assert live["session"]["lesson_title"] == "CPU Scheduling"
    assert [e["event_type"] for e in live["events"]] == ["hand_raise", "speaking", "mobile_phone", "hand_raise"]
    assert client.get(f"/api/events/live?after={live['events'][2]['id']}", headers=room["admin"]).json()["events"] == live["events"][3:]
    assert client.get("/api/events/live", headers=room["other"]).json() == {"session": None, "events": []}

    for students in (30, 34, 28):
        client.patch(f"/api/sessions/{room['id']}", json={"students": students}, headers=room["t"])
    report = client.get("/api/reports", headers=room["t"]).json()["sessions"]
    assert len(report) == 1 and report[0]["students"] == 34 and report[0]["ended_at"] is None
    assert report[0]["events"] == {"hand_raise": 2, "speaking": 1, "mobile_phone": 1}
    assert client.patch(f"/api/sessions/{room['id']}", json={"ended": True}, headers=room["t"]).json()["ended_at"]
    assert client.get("/api/events/live", headers=room["t"]).json()["session"] is None
    assert client.patch(f"/api/sessions/{room['id']}", json={"students": 90}, headers=room["t"]).status_code == 409
    # the last events of a closed page arrive a moment later; after two minutes the session is locked
    assert client.post("/api/events", json=event(room), headers=room["t"]).status_code == 201
    with SessionLocal() as db:
        db.get(ClassroomSession, room["id"]).ended_at -= SILENT + timedelta(seconds=5)
        db.commit()
    assert client.post("/api/events", json=event(room), headers=room["t"]).status_code == 409


def test_access(client, room):
    for method, path, body in (("post", "/api/events", event(room)), ("get", "/api/events/live", None), ("get", "/api/reports", None),
                               ("post", "/api/sessions", {"course_id": room["course"]})):
        extra = {"json": body} if body else {}
        assert getattr(client, method)(path, headers=room["s"], **extra).status_code == 403
        assert getattr(client, method)(path, **extra).status_code == 401
    assert client.post("/api/events", json=event(room), headers=room["other"]).status_code == 404
    assert client.patch(f"/api/sessions/{room['id']}", json={"ended": True}, headers=room["other"]).status_code == 404
    assert client.delete(f"/api/sessions/{room['id']}", headers=room["other"]).status_code == 404
    assert client.post("/api/sessions", json={"course_id": room["course"]}, headers=room["other"]).status_code == 404
    assert client.post("/api/sessions", json={"course_id": room["course"], "lesson_id": 999}, headers=room["t"]).status_code == 404
    assert client.get("/api/reports", headers=room["other"]).json()["sessions"] == []
    assert len(client.get("/api/reports", headers=room["admin"]).json()["sessions"]) == 1


@pytest.mark.parametrize("wrong", [
    {"event_type": "sleeping"}, {"confidence": 1.4}, {"event_time": "2026-12-26T10:00:00"}, {"event_time": now(60)}, {"event_time": now(-60)},
])
def test_wrong_events_are_refused(client, room, wrong):
    assert client.post("/api/events", json=[event(room), event(room, **wrong)], headers=room["t"]).status_code == 422
    with SessionLocal() as db:
        assert db.query(ClassroomEvent).count() == 0            # all or nothing


def test_lost_session_ends_at_its_last_sign_of_life(client, room):
    with SessionLocal() as db:
        session = db.get(ClassroomSession, room["id"])
        session.started_at -= timedelta(hours=1)
        session.last_seen_at = seen = datetime.now(timezone.utc) - SILENT - timedelta(seconds=5)
        db.commit()
    assert client.get("/api/events/live", headers=room["t"]).json()["session"] is None
    ended = client.get("/api/reports", headers=room["t"]).json()["sessions"][0]["ended_at"]
    assert datetime.fromisoformat(ended) == seen
    client.post("/api/sessions", json={"course_id": room["course"], "source": "demo"}, headers=room["t"])
    with SessionLocal() as db:
        assert db.get(ClassroomSession, room["id"]).ended_at == seen
    newest = client.get("/api/reports", headers=room["t"]).json()["sessions"][0]
    assert newest["source"] == "demo" and newest["lesson"] == "Operating Systems"


def test_doubts_without_names_and_removal(client, room):
    with SessionLocal() as db:
        student = db.query(User).filter_by(role="student").one()
        db.add(Question(lesson_id=room["lesson"], student_id=student.id, session_id=room["id"], question_text="What is a quantum?",
                        answer_text=None, asked_at=datetime.now(timezone.utc)))
        db.commit()
    client.post("/api/events", json=event(room), headers=room["t"])
    report = client.get("/api/reports", headers=room["t"])
    assert report.json()["doubts"][0]["topic"] == "CPU Scheduling" and "Test Student" not in report.text
    client.delete(f"/api/teacher/courses/{room['course']}", headers=room["t"])
    assert client.get("/api/reports", headers=room["t"]).json()["sessions"][0]["course"] == "Operating Systems"      # the report stays
    assert client.delete(f"/api/sessions/{room['id']}", headers=room["t"]).status_code == 204
    with SessionLocal() as db:
        assert db.query(ClassroomEvent).count() == 0


def test_times_carry_their_zone(client, room):
    """Without a zone the browser shows UTC as local time, 5:30 hours wrong in India."""
    entry = client.get("/api/teacher/logbook", headers=room["t"]).json()["entries"][0]
    assert datetime.fromisoformat(entry["created_at"]).utcoffset() == timedelta(0)
