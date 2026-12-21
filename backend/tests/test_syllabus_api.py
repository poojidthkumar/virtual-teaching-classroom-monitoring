"""Syllabus upload API (Module 1 integration, step 2)."""
from app.db.session import SessionLocal
from app.models import Lesson, Topic
from tests.conftest import auth_header
from tests.test_syllabus_parser import OS_SYLLABUS


def new_course(client, token, name="Operating Systems"):
    return client.post("/api/teacher/courses", json={"course_name": name}, headers=auth_header(token)).json()["id"]


def test_upload_file_creates_topics(client, tokens):
    cid = new_course(client, tokens["teacher"])
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=auth_header(tokens["teacher"]),
                    files={"file": ("os.txt", OS_SYLLABUS.encode(), "text/plain")})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["syllabus_status"] == "analyzed"
    assert body["topic_count"] == 10
    assert body["units"][0]["unit_name"] == "Unit 1: INTRODUCTION TO OPERATING SYSTEMS"
    status = client.get(f"/api/teacher/courses/{cid}/syllabus-status", headers=auth_header(tokens["teacher"])).json()
    assert status["has_syllabus"] is True


def test_paste_text_and_replace(client, tokens):
    cid = new_course(client, tokens["teacher"])
    h = auth_header(tokens["teacher"])
    client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, data={"text": OS_SYLLABUS})
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, data={"text": "UNIT 1: Basics\nVariables, Loops"})
    assert r.status_code == 201
    assert r.json()["topic_count"] == 2
    assert client.get(f"/api/teacher/courses/{cid}/topics", headers=h).json()["topic_count"] == 2


def test_errors(client, tokens):
    cid = new_course(client, tokens["teacher"])
    h = auth_header(tokens["teacher"])
    assert client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h).status_code == 422
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, data={"text": "no units here"})
    assert r.status_code == 422 and "No units found" in r.json()["detail"]
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, files={"file": ("x.jpg", b"123", "image/jpeg")})
    assert r.status_code == 422
    big = b"UNIT 1: A\n" + b"x" * (5 * 1024 * 1024)
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, files={"file": ("big.txt", big, "text/plain")})
    assert r.status_code == 413


def test_cannot_replace_after_lessons_exist(client, tokens):
    cid = new_course(client, tokens["teacher"])
    h = auth_header(tokens["teacher"])
    client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, data={"text": OS_SYLLABUS})
    with SessionLocal() as db:
        topic = db.query(Topic).filter_by(course_id=cid).first()
        db.add(Lesson(topic_id=topic.id, lesson_title="x"))
        db.commit()
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, data={"text": OS_SYLLABUS})
    assert r.status_code == 409


def test_ownership_and_roles(client, tokens):
    cid = new_course(client, tokens["teacher"])
    r = client.post(f"/api/teacher/courses/{cid}/syllabus", headers=auth_header(tokens["teacher2"]), data={"text": OS_SYLLABUS})
    assert r.status_code == 404
    assert client.get(f"/api/teacher/courses/{cid}/topics", headers=auth_header(tokens["student"])).status_code == 403
