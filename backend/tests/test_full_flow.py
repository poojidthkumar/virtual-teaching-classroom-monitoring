"""One course through all three dashboards (M2-P08): Admin, Teacher, Student, and back in the reports."""
import json

import pytest

from app.api.doubts import get_doubt_llm
from app.api.generation import get_llm_call
from app.main import app
from tests.conftest import auth_header, login
from tests.test_generation import SYLLABUS, fake_llm

PASSWORD = "Class#2026"


@pytest.fixture
def ai():
    app.dependency_overrides[get_llm_call] = lambda: fake_llm
    app.dependency_overrides[get_doubt_llm] = lambda: lambda messages: json.dumps({"steps": [{"say": "It is a running program."}]})
    yield
    app.dependency_overrides.clear()


def test_admin_teacher_student_and_reports(client, tokens, ai):
    def call(who, method, path, expected=200, **more):
        r = client.request(method, path, headers=who, **more)
        assert r.status_code == expected, f"{method} {path}: {r.status_code} {r.text[:200]}"
        return r.json() if r.content else None

    # Admin creates both accounts; they can log in with the given password
    admin = auth_header(tokens["admin"])
    before = call(admin, "GET", "/api/admin/users")
    for name, email, role in (("Meena R", "meena@college.edu", "teacher"), ("Karthik S", "karthik@college.edu", "student")):
        call(admin, "POST", "/api/admin/users", 201, json={"name": name, "email": email, "role": role, "password": PASSWORD})
    after = call(admin, "GET", "/api/admin/users")
    assert after["total"] == before["total"] + 2
    teacher, student = (auth_header(login(client, email, PASSWORD).json()["access_token"]) for email in ("meena@college.edu", "karthik@college.edu"))

    # Teacher: course, syllabus, AI lessons, review
    course = call(teacher, "POST", "/api/teacher/courses", 201, json={"course_name": "Operating Systems"})["id"]
    call(teacher, "POST", f"/api/teacher/courses/{course}/syllabus", 201, data={"text": SYLLABUS})
    call(teacher, "POST", f"/api/teacher/courses/{course}/generate", 202)
    lessons = [lesson for unit in call(teacher, "GET", f"/api/teacher/courses/{course}/lessons")["units"] for lesson in unit["lessons"]]
    first = next(lesson["id"] for lesson in lessons if lesson["status"] == "draft")
    summary = call(teacher, "GET", "/api/teacher/dashboard/summary")
    pending = summary["counts"]["pending_approvals"]
    assert pending >= 1

    # Nothing is open for students before the approval
    assert not [c for c in call(student, "GET", "/api/student/courses/catalog") if c["id"] == course and not c["coming_soon"]]
    call(student, "GET", f"/api/student/lessons/{first}", 404)
    call(teacher, "POST", f"/api/teacher/lessons/{first}/approve")
    assert call(teacher, "GET", "/api/teacher/dashboard/summary")["counts"]["pending_approvals"] == pending - 1

    # Student: enrol, learn, ask, complete
    call(student, "POST", f"/api/student/courses/{course}/enroll", 201)
    lesson = call(student, "GET", f"/api/student/lessons/{first}")
    assert lesson["lines"] and lesson["teacher_name"] == "Meena R"
    call(student, "PUT", f"/api/student/lessons/{first}/position", 204, json={"line": 2})
    assert call(student, "GET", f"/api/student/lessons/{first}")["position"] == 2
    assert call(student, "POST", "/api/doubt/ask", 201, json={"lesson_id": first, "question": "What is a process?"})["answer"] == "It is a running program."
    call(student, "POST", f"/api/student/lessons/{first}/complete", 204)
    assert call(student, "GET", "/api/student/dashboard")["courses"][0]["percent"] == 100

    # Back at the teacher and the admin
    call(teacher, "POST", "/api/sessions", 201, json={"course_id": course})
    for who in (teacher, admin):
        report = call(who, "GET", "/api/reports")
        assert [d["question"] for d in report["doubts"]] == ["What is a process?"] and len(report["sessions"]) == 1
        assert "Karthik" not in json.dumps(report)
    assert call(auth_header(tokens["teacher2"]), "GET", "/api/reports") == {"sessions": [], "doubts": []}

    # Each dashboard is closed for the other roles
    for who, path in ((student, "/api/teacher/dashboard/summary"), (student, "/api/admin/users"), (teacher, "/api/student/dashboard"),
                      (teacher, "/api/admin/system-status"), (admin, "/api/student/dashboard")):
        call(who, "GET", path, 403)

    # A disabled account is out at once
    pupil = next(u for u in after["users"] if u["email"] == "karthik@college.edu")
    call(admin, "PATCH", f"/api/admin/users/{pupil['id']}", json={"is_active": False})
    call(student, "GET", "/api/student/dashboard", 401)


