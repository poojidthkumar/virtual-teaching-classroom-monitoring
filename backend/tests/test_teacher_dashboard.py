"""Teacher Dashboard summary API (M2-P02)."""
from app.db.session import SessionLocal
from app.models import Lesson, LessonApproval, Topic, User
from tests.conftest import auth_header

URL = "/api/teacher/dashboard/summary"


def add_course(client, token, name, syllabus=None):
    body = {"course_name": name}
    if syllabus:
        body["syllabus_text"] = syllabus
    response = client.post("/api/teacher/courses", json=body, headers=auth_header(token))
    assert response.status_code == 201
    return response.json()["id"]


def add_lessons(course_id, teacher_email, statuses):
    with SessionLocal() as db:
        teacher = db.query(User).filter_by(email=teacher_email).one()
        topic = Topic(course_id=course_id, unit_name="Unit 1", topic_name=f"Topic {course_id}")
        for i, status in enumerate(statuses):
            lesson = Lesson(topic=topic, lesson_title=f"Lesson {i}")
            lesson.approval = LessonApproval(teacher_id=teacher.id, status=status)
            db.add(lesson)
        db.commit()


def test_empty_dashboard(client, tokens):
    body = client.get(URL, headers=auth_header(tokens["teacher"])).json()
    assert body["counts"]["courses"] == 0
    assert body["courses"] == [] and body["alerts"] == []


def test_counts_courses_and_alerts(client, tokens):
    os_id = add_course(client, tokens["teacher"], "Operating Systems", syllabus="Unit 1: Processes")
    add_course(client, tokens["teacher"], "Computer Networks")
    add_lessons(os_id, "teacher@test.com", ["draft", "pending", "approved", "rejected"])

    body = client.get(URL, headers=auth_header(tokens["teacher"])).json()
    c = body["counts"]
    assert c == {
        "courses": 2, "courses_without_syllabus": 1, "topics": 1, "lessons": 4,
        "pending_approvals": 2, "approved_lessons": 1, "rejected_lessons": 1,
        "enrolled_students": 0,
    }
    os_row = next(x for x in body["courses"] if x["id"] == os_id)
    assert (os_row["lesson_count"], os_row["pending_count"], os_row["approved_count"]) == (4, 2, 1)

    messages = [a["message"] for a in body["alerts"]]
    assert "Rejected lessons in Operating Systems can be regenerated." in messages
    assert not any("review" in m for m in messages)         # the number of lessons to review is not an alert
    assert "Upload a syllabus for Computer Networks to start lesson generation." in messages


def test_only_own_courses_are_counted(client, tokens):
    add_course(client, tokens["teacher2"], "Other Teacher Course")
    body = client.get(URL, headers=auth_header(tokens["teacher"])).json()
    assert body["counts"]["courses"] == 0


def test_role_guard(client, tokens):
    assert client.get(URL).status_code == 401
    assert client.get(URL, headers=auth_header(tokens["student"])).status_code == 403
    assert client.get(URL, headers=auth_header(tokens["admin"])).status_code == 403
