"""Student flow: Login -> Select Course -> Open Approved Lesson (M2-K09)."""
import json

import pytest

from app.db.session import SessionLocal
from app.models import Lesson, LessonApproval, Topic
from tests.conftest import PASSWORD, auth_header, login


@pytest.fixture
def course(client, tokens):
    """A course with one approved, one draft and one rejected lesson."""
    h = auth_header(tokens["teacher"])
    cid = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    with SessionLocal() as db:
        rows = [Lesson(topic=Topic(course_id=cid, unit_name="Unit 1", topic_name=name), lesson_title=name,
                       lesson_content=json.dumps({"explanation": f"{name} is explained here. It is simple.", "examples": ["A daily example."]}),
                       approval=LessonApproval(teacher_id=1, status=status)) for name, status in
                (("Paging", "approved"), ("Deadlock", "draft"), ("Threads", "rejected"))]
        db.add_all(rows)
        db.commit()
        return {"id": cid, **{r.lesson_title: r.id for r in rows}}


def test_login_course_lesson(client, tokens, course):
    # 1. Login
    answer = login(client, "student@test.com").json()
    assert answer["user"]["role"] == "student"
    h = auth_header(answer["access_token"])
    empty = client.get("/api/student/dashboard", headers=h).json()
    assert empty["courses"] == [] and empty["continue_learning"] is None

    # 2. Select a course
    found = next(c for c in client.get("/api/student/courses/catalog", headers=h).json() if c["id"] == course["id"])
    assert found["approved_lessons"] == 1 and not found["enrolled"] and not found["coming_soon"]
    assert client.post(f"/api/student/courses/{course['id']}/enroll", headers=h).status_code in (200, 201)

    # 3. Only the approved lesson is in the list
    units = client.get(f"/api/student/courses/{course['id']}/lessons", headers=h).json()["units"]
    assert [lesson["lesson_title"] for unit in units for lesson in unit["lessons"]] == ["Paging"]

    # 4. Open it, stop, and continue from the same line
    lesson = client.get(f"/api/student/lessons/{course['Paging']}", headers=h).json()
    assert lesson["position"] == 0 and any("Paging is explained here" in line["text"] for line in lesson["lines"])
    client.put(f"/api/student/lessons/{course['Paging']}/position", json={"line": 3}, headers=h)
    going_on = client.get("/api/student/dashboard", headers=h).json()["continue_learning"]
    assert going_on["lesson_id"] == course["Paging"]
    assert client.get(f"/api/student/lessons/{course['Paging']}", headers=h).json()["position"] == 3


@pytest.mark.parametrize("name", ["Deadlock", "Threads"])
def test_lessons_without_approval_stay_closed(client, tokens, course, name):
    h = auth_header(tokens["student"])
    client.post(f"/api/student/courses/{course['id']}/enroll", headers=h)
    for method, path, body in (("GET", "", None), ("POST", "/complete", None), ("PUT", "/position", {"line": 1}), ("GET", "/speech/0", None),
                               ("GET", "/translation?language=ta", None)):
        assert client.request(method, f"/api/student/lessons/{course[name]}{path}", json=body, headers=h).status_code == 404, path
    assert client.post("/api/doubt/ask", json={"lesson_id": course[name], "question": "What is it?"}, headers=h).status_code == 404


def test_without_enrolment_or_after_leaving(client, tokens, course):
    h = auth_header(tokens["student"])
    lesson = f"/api/student/lessons/{course['Paging']}"
    assert client.get(lesson, headers=h).status_code == 404
    client.post(f"/api/student/courses/{course['id']}/enroll", headers=h)
    assert client.get(lesson, headers=h).status_code == 200
    client.delete(f"/api/student/courses/{course['id']}/enroll", headers=h)
    assert client.get(lesson, headers=h).status_code == 404


def test_wrong_login(client, tokens):
    assert login(client, "nobody@test.com").status_code == 401
    assert login(client, "student@test.com", PASSWORD + "x").status_code == 401
    assert client.get("/api/student/dashboard").status_code == 401
    assert client.get("/api/student/dashboard", headers=auth_header("not-a-token")).status_code == 401
