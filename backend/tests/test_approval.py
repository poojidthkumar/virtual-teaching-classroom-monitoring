"""Lesson review and approval API (Module 1 integration step 4, M2-P05).

Draft -> edit -> Approved (locked) or Rejected (with feedback) -> edit or
regenerate -> Draft.
"""
import json

import pytest

from app.api.generation import get_llm_call
from app.db.session import SessionLocal
from app.main import app
from app.models import Lesson, LessonApproval, Topic
from tests.conftest import auth_header
from tests.test_generation import fake_llm

PACKAGE = {
    "title": "What is a process?",
    "explanation": "A process is a program in execution.",
    "examples": ["Opening a browser starts a process.", "A compiler run is a process."],
    "activities": ["Draw the states", "List running processes", "Discuss"],
    "quiz": [{"question": f"Question {i}?", "options": ["a", "b", "c", "d"], "answer": 0} for i in range(3)],
    "spoken_script": "Today's lesson is processes.",
}


@pytest.fixture
def lesson(client, tokens):
    """A course with two units and three draft lessons; returns the first lesson id."""
    h = auth_header(tokens["teacher"])
    cid = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    with SessionLocal() as db:
        t1 = Topic(course_id=cid, unit_name="Unit 1: Processes", topic_name="Process")
        t2 = Topic(course_id=cid, unit_name="Unit 2: Memory", topic_name="Paging")
        ids = []
        for topic in (t1, t1, t2):
            item = Lesson(topic=topic, lesson_title=PACKAGE["title"], lesson_content=json.dumps(PACKAGE))
            item.approval = LessonApproval(teacher_id=1, status="draft")
            db.add(item)
            db.flush()
            ids.append(item.id)
        db.commit()
    return {"course": cid, "id": ids[0], "ids": ids}


def url(lesson_id, action=""):
    return f"/api/teacher/lessons/{lesson_id}{action}"


def test_course_lessons_grouped_by_unit(client, tokens, lesson):
    body = client.get(f"/api/teacher/courses/{lesson['course']}/lessons", headers=auth_header(tokens["teacher"])).json()
    assert [u["unit_name"] for u in body["units"]] == ["Unit 1: Processes", "Unit 2: Memory"]
    assert len(body["units"][0]["lessons"]) == 2
    assert body["counts"]["draft"] == 3 and body["counts"]["total"] == 3


def test_get_and_edit_draft(client, tokens, lesson):
    h = auth_header(tokens["teacher"])
    got = client.get(url(lesson["id"]), headers=h).json()
    assert got["status"] == "draft" and got["locked"] is False
    assert len(got["content"]["quiz"]) == 3

    r = client.patch(url(lesson["id"]), headers=h, json={
        "lesson_title": "Processes explained", "explanation": "A process is a running program with its own memory.",
        "examples": ["Browser", " ", "Compiler"]})
    assert r.status_code == 200
    body = r.json()
    assert body["lesson_title"] == "Processes explained"
    assert body["content"]["examples"] == ["Browser", "Compiler"]          # blank removed
    assert body["content"]["activities"] == PACKAGE["activities"]           # untouched fields kept


def test_approve_locks_the_lesson(client, tokens, lesson):
    h = auth_header(tokens["teacher"])
    r = client.post(url(lesson["id"], "/approve"), headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "approved" and r.json()["locked"] and r.json()["approved_at"]

    assert client.patch(url(lesson["id"]), headers=h, json={"lesson_title": "Changed title"}).status_code == 409
    assert client.post(url(lesson["id"], "/reject"), headers=h, json={"feedback": "Too short"}).status_code == 409
    assert client.post(url(lesson["id"], "/approve"), headers=h).status_code == 409


def test_reject_needs_feedback_and_edit_returns_to_draft(client, tokens, lesson):
    h = auth_header(tokens["teacher"])
    assert client.post(url(lesson["id"], "/reject"), headers=h, json={"feedback": "no"}).status_code == 422
    r = client.post(url(lesson["id"], "/reject"), headers=h, json={"feedback": "Add a real-world example"})
    assert r.json()["status"] == "rejected" and r.json()["feedback"] == "Add a real-world example"
    r = client.patch(url(lesson["id"]), headers=h, json={"examples": ["A bank queue", "A print queue"]})
    assert r.json()["status"] == "draft"


def test_invalid_quiz_is_rejected(client, tokens, lesson):
    bad = [{"question": "Which?", "options": ["a", "b", "c"], "answer": 0}]
    r = client.patch(url(lesson["id"]), headers=auth_header(tokens["teacher"]), json={"quiz": bad})
    assert r.status_code == 422


def test_regenerate(client, tokens, lesson):
    h = auth_header(tokens["teacher"])
    assert client.post(url(lesson["id"], "/regenerate"), headers=h).status_code == 503   # no LLM key
    app.dependency_overrides[get_llm_call] = lambda: fake_llm
    try:
        client.post(url(lesson["id"], "/reject"), headers=h, json={"feedback": "Please rewrite"})
        r = client.post(url(lesson["id"], "/regenerate"), headers=h)
        assert r.status_code == 200
        assert r.json()["status"] == "draft" and r.json()["feedback"] is None
        assert r.json()["content"]["explanation"] == "Process explained simply."
    finally:
        app.dependency_overrides.pop(get_llm_call, None)


def test_only_teachers_can_approve_lessons(client, tokens, lesson):
    """Teacher 200, other teacher 404, student 403, no token 401."""
    assert client.post(url(lesson["id"], "/approve"), headers=auth_header(tokens["teacher2"])).status_code == 404
    assert client.post(url(lesson["id"], "/approve"), headers=auth_header(tokens["student"])).status_code == 403
    assert client.post(url(lesson["id"], "/approve")).status_code == 401
    assert client.post(url(lesson["id"], "/approve"), headers=auth_header(tokens["teacher"])).status_code == 200


def test_dashboard_counts_follow_review(client, tokens, lesson):
    h = auth_header(tokens["teacher"])
    client.post(url(lesson["ids"][0], "/approve"), headers=h)
    client.post(url(lesson["ids"][1], "/reject"), headers=h, json={"feedback": "Needs more detail"})
    counts = client.get("/api/teacher/dashboard/summary", headers=h).json()["counts"]
    assert (counts["approved_lessons"], counts["rejected_lessons"], counts["pending_approvals"]) == (1, 1, 1)


def test_remove_lesson(client, tokens, lesson):
    h = auth_header(tokens["teacher"])
    first, second, _ = lesson["ids"]
    assert client.delete(url(first), headers=auth_header(tokens["teacher2"])).status_code == 404
    assert client.delete(url(first), headers=h).status_code == 204
    assert client.get(url(first), headers=h).status_code == 404
    client.post(url(second, "/approve"), headers=h)
    assert client.delete(url(second), headers=h).status_code == 409          # published lessons stay
