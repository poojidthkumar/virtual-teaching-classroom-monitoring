"""Student Dashboard, enrollment and approved-only lessons (M2-P04)."""
import json

import pytest

from app.db.session import SessionLocal
from app.models import Course, Lesson, LessonApproval, Topic
from tests.conftest import auth_header

STATUSES = ["approved", "approved", "draft", "rejected", "approved"]


@pytest.fixture
def course(client, tokens):
    """OS course: 5 lessons, 3 approved (two units). A second course has only drafts."""
    h = auth_header(tokens["teacher"])
    os_id = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    draft_id = client.post("/api/teacher/courses", json={"course_name": "Drafts Only"}, headers=h).json()["id"]
    ids = []
    with SessionLocal() as db:
        t1 = Topic(course_id=os_id, unit_name="Unit 1", topic_name="Processes")
        t2 = Topic(course_id=os_id, unit_name="Unit 2", topic_name="Memory")
        for i, status in enumerate(STATUSES):
            lesson = Lesson(topic=t1 if i < 3 else t2, lesson_title=f"Lesson {i}")
            lesson.approval = LessonApproval(teacher_id=1, status=status)
            db.add(lesson)
            db.flush()
            ids.append(lesson.id)
        d = Lesson(topic=Topic(course_id=draft_id, unit_name="Unit 1", topic_name="X"), lesson_title="Hidden draft")
        d.approval = LessonApproval(teacher_id=1, status="draft")
        db.add(d)
        db.commit()
    return {"os": os_id, "drafts": draft_id, "lessons": ids}


def S(tokens):
    return auth_header(tokens["student"])


def test_catalog_shows_courses_in_review_as_coming_soon(client, tokens, course):
    before = client.get("/api/student/courses/catalog", headers=S(tokens)).json()
    assert [c["course_name"] for c in before] == ["Operating Systems"]     # no syllabus yet: not listed
    with SessionLocal() as db:
        db.get(Course, course["drafts"]).syllabus_status = "analyzed"
        db.commit()
    catalog = client.get("/api/student/courses/catalog", headers=S(tokens)).json()
    assert [(c["course_name"], c["coming_soon"]) for c in catalog] == [("Operating Systems", False), ("Drafts Only", True)]
    r = client.post(f"/api/student/courses/{course['drafts']}/enroll", headers=S(tokens))
    assert r.status_code == 409 and "coming soon" in r.json()["detail"]


def test_enrollment_count_is_shown_to_students_and_teacher(client, tokens, course):
    client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))
    assert client.get("/api/student/courses/catalog", headers=S(tokens)).json()[0]["enrolled_count"] == 1
    d = client.get("/api/teacher/dashboard/summary", headers=auth_header(tokens["teacher"])).json()
    assert d["counts"]["enrolled_students"] == 1
    assert {c["course_name"]: c["enrolled_count"] for c in d["courses"]} == {"Operating Systems": 1, "Drafts Only": 0}


def test_lesson_continues_where_the_student_stopped(client, tokens, course):
    first, _, draft, _, _ = course["lessons"]
    client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))
    url = f"/api/student/lessons/{first}"
    assert client.get(url, headers=S(tokens)).json()["position"] == 0
    for line in (4, 7):
        assert client.put(f"{url}/position", json={"line": line}, headers=S(tokens)).status_code == 204
    assert client.get(url, headers=S(tokens)).json()["position"] == 7
    assert client.put(f"{url}/position", json={"line": -1}, headers=S(tokens)).status_code == 422
    assert client.put(f"/api/student/lessons/{draft}/position", json={"line": 1}, headers=S(tokens)).status_code == 404


def test_catalog_lists_only_courses_with_approved_lessons(client, tokens, course):
    catalog = client.get("/api/student/courses/catalog", headers=S(tokens)).json()
    assert [c["course_name"] for c in catalog] == ["Operating Systems"]
    assert catalog[0]["approved_lessons"] == 3 and catalog[0]["enrolled"] is False
    assert catalog[0]["teacher_name"] == "Test Teacher"


def test_enroll_and_dashboard(client, tokens, course):
    empty = client.get("/api/student/dashboard", headers=S(tokens)).json()
    assert empty["counts"]["enrolled_courses"] == 0 and empty["continue_learning"] is None

    r = client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))
    assert r.status_code == 201 and r.json()["enrolled"] is True
    assert client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens)).status_code == 409

    d = client.get("/api/student/dashboard", headers=S(tokens)).json()
    assert d["counts"] == {"enrolled_courses": 1, "available_lessons": 3, "completed_lessons": 0, "overall_percent": 0}
    assert d["continue_learning"]["lesson_title"] == "Lesson 0"


def test_lessons_are_approved_only_and_need_enrollment(client, tokens, course):
    url = f"/api/student/courses/{course['os']}/lessons"
    assert client.get(url, headers=S(tokens)).status_code == 404          # not enrolled
    client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))
    body = client.get(url, headers=S(tokens)).json()
    titles = [l["lesson_title"] for u in body["units"] for l in u["lessons"]]
    assert titles == ["Lesson 0", "Lesson 1", "Lesson 4"]                  # draft and rejected hidden


def test_completion_percent(client, tokens, course):
    client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))
    first, _, draft, _, last = course["lessons"]
    assert client.post(f"/api/student/lessons/{first}/complete", headers=S(tokens)).status_code == 204
    assert client.post(f"/api/student/lessons/{first}/complete", headers=S(tokens)).status_code == 204   # idempotent
    assert client.post(f"/api/student/lessons/{draft}/complete", headers=S(tokens)).status_code == 404   # not approved

    d = client.get("/api/student/dashboard", headers=S(tokens)).json()
    assert d["courses"][0]["percent"] == 33 and d["counts"]["completed_lessons"] == 1
    assert d["continue_learning"]["lesson_title"] == "Lesson 1"
    lessons = client.get(f"/api/student/courses/{course['os']}/lessons", headers=S(tokens)).json()
    assert lessons["percent"] == 33


def test_unenroll(client, tokens, course):
    client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))
    assert client.delete(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens)).status_code == 204
    assert client.delete(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens)).status_code == 404
    assert client.post("/api/student/courses/999/enroll", headers=S(tokens)).status_code == 404


def test_role_guard(client, tokens, course):
    assert client.get("/api/student/dashboard").status_code == 401
    assert client.get("/api/student/dashboard", headers=auth_header(tokens["teacher"])).status_code == 403
    assert client.post(f"/api/student/courses/{course['os']}/enroll", headers=auth_header(tokens["admin"])).status_code == 403


def test_open_lesson_returns_content_and_sets_continue_learning(client, tokens, course):
    first, second, draft, rejected, _ = course["lessons"]
    with SessionLocal() as db:
        db.get(Lesson, second).lesson_content = json.dumps({
            "explanation": "A process is a running program.", "examples": ["A browser tab."], "activities": ["Draw it"],
            "quiz": [{"question": "What is a process?", "options": ["a", "b", "c", "d"], "answer": 1}],
            "spoken_script": "Today's lesson is Processes."})
        db.commit()
    url = f"/api/student/lessons/{second}"
    assert client.get(url, headers=S(tokens)).status_code == 404                    # not enrolled
    client.post(f"/api/student/courses/{course['os']}/enroll", headers=S(tokens))

    body = client.get(url, headers=S(tokens)).json()
    assert body["lesson_title"] == "Lesson 1" and body["course_name"] == "Operating Systems"
    assert body["teacher_name"] == "Test Teacher" and body["completed"] is False
    assert body["content"]["spoken_script"] == "Today's lesson is Processes."
    assert body["content"]["quiz"][0]["answer"] == 1
    # The opened lesson becomes "Continue learning", ahead of the first unfinished one
    d = client.get("/api/student/dashboard", headers=S(tokens)).json()
    assert d["continue_learning"]["lesson_id"] == second

    client.post(f"{url}/complete", headers=S(tokens))
    assert client.get(url, headers=S(tokens)).json()["completed"] is True
    for hidden in (draft, rejected, 999):
        assert client.get(f"/api/student/lessons/{hidden}", headers=S(tokens)).status_code == 404
    assert client.get(url, headers=auth_header(tokens["teacher"])).status_code == 403
