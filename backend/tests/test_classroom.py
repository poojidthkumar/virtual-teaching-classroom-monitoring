"""Class page, covers, references, recap, logbook and the public introduction (review corrections, part 2)."""
import pytest
from tests.conftest import auth_header

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.main import app
from app.api.student_learning import get_speech_service
from app.models.classroom import LogEntry, TeacherTask
from app.models.lesson import Lesson, LessonApproval, Topic
from app.services import logbook
from app.services.official_sites import check_official
from app.services.recap import CHARS_PER_SECOND, recap_lines

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50


@pytest.fixture
def course(client, tokens):
    h = auth_header(tokens["teacher"])
    cid = client.post("/api/teacher/courses", json={"course_name": "Python"}, headers=h).json()["id"]
    with SessionLocal() as db:
        ids = []
        for name, status in (("Loops", "approved"), ("Lists", "draft")):
            topic = Topic(course_id=cid, unit_name="Unit 1: Basics", topic_name=name)
            db.add(topic)
            db.flush()
            lesson = Lesson(topic_id=topic.id, lesson_title=name, lesson_content=f"{name} repeat work. They save time.")
            lesson.approval = LessonApproval(teacher_id=1, status=status)
            db.add(lesson)
            db.flush()
            ids.append(lesson.id)
        db.commit()
    client.post(f"/api/student/courses/{cid}/enroll", headers=auth_header(tokens["student"]))
    return {"id": cid, "lessons": ids, "t": h, "s": auth_header(tokens["student"]), "other": auth_header(tokens["teacher2"])}


def test_class_page_for_teacher_and_student(client, course):
    url = f"/api/classes/{course['id']}"
    post = client.post(f"/api/teacher/courses/{course['id']}/posts", json={"text": " Test on Monday "}, headers=course["t"])
    assert post.status_code == 201 and post.json()["text"] == "Test on Monday"
    teacher = client.get(url, headers=course["t"]).json()
    assert teacher["students"] == ["Test Student"] and len(teacher["units"][0]["lessons"]) == 2
    student = client.get(url, headers=course["s"]).json()
    assert student["students"] == [] and student["enrolled_count"] == 1
    assert [l["lesson_title"] for l in student["units"][0]["lessons"]] == ["Loops"]      # drafts stay hidden
    assert student["posts"][0]["text"] == "Test on Monday"
    assert client.get(url, headers=course["other"]).status_code == 404
    assert client.get(url).status_code == 401
    assert client.delete(f"/api/teacher/posts/{post.json()['id']}", headers=course["other"]).status_code == 404
    assert client.delete(f"/api/teacher/posts/{post.json()['id']}", headers=course["t"]).status_code == 204


def test_cover_and_template(client, course):
    url = f"/api/teacher/courses/{course['id']}"
    send = lambda data, h=course["t"]: client.post(f"{url}/cover", files={"file": ("a.png", data, "image/png")}, headers=h)
    assert send(b"<svg onload=alert(1)>").status_code == 422
    assert send(PNG + b"0" * 3 * 1024 * 1024).status_code == 413
    assert send(PNG, course["other"]).status_code == 404
    cover = send(PNG).json()["cover"]
    assert client.get(cover).content == PNG
    assert client.get("/api/student/dashboard", headers=course["s"]).json()["courses"][0]["cover"] == cover
    assert client.get("/api/teacher/dashboard/summary", headers=course["t"]).json()["courses"][0]["cover"] == cover
    assert client.put(f"{url}/look", json={"theme": "circuit"}, headers=course["t"]).json() == {"theme": "circuit", "cover": None}
    assert client.get(cover).status_code == 404                       # the old picture is deleted
    assert client.put(f"{url}/look", json={"theme": "url(x)"}, headers=course["t"]).status_code == 422
    assert client.get("/api/public/covers/..%2F..%2Ftest.sqlite3").status_code == 404
    again = send(PNG).json()["cover"]
    assert client.delete(url, headers=course["t"]).status_code == 204
    assert client.get(again).status_code == 404


@pytest.mark.parametrize("url, good", [
    ("https://docs.python.org/3/tutorial/", True), ("https://nptel.ac.in/courses/106106145", True), ("https://www.nasa.gov/a.jpg", True),
    ("http://python.org", False), ("https://python.org.evil.com/", False), ("https://evilpython.org/", False),
    ("https://user@python.org/", False), ("https://python.org:8080/", False), ("https://www.youtube.com/watch?v=1", False),
    ("javascript:alert(1)", False), ("https://[bad", False), ('https://python.org/"onclick', False),
])
def test_only_official_websites(url, good):
    if good:
        assert check_official(f" {url} ") == url
    else:
        with pytest.raises(ValueError):
            check_official(url)


def test_references_reach_the_student(client, course):
    lesson = course["lessons"][0]                                     # published: references are still allowed
    url = f"/api/teacher/lessons/{lesson}/references"
    body = {"kind": "link", "title": "Python tutorial", "url": "https://docs.python.org/3/tutorial/"}
    assert client.post(url, json=body, headers=course["other"]).status_code == 404
    assert client.post(url, json={**body, "url": "https://blog.example.com/"}, headers=course["t"]).status_code == 422
    saved = client.post(url, json=body, headers=course["t"]).json()
    opened = client.get(f"/api/student/lessons/{lesson}", headers=course["s"]).json()
    assert opened["references"] == [saved] and opened["recap"]
    assert client.delete(f"/api/teacher/references/{saved['id']}", headers=course["other"]).status_code == 404
    assert client.delete(f"/api/teacher/references/{saved['id']}", headers=course["t"]).status_code == 204


def test_recap_is_about_one_minute_and_in_order():
    lines = [{"kind": "greet", "source": "Hello everyone!"}, {"kind": "topic", "source": "Today's lesson is Loops."}]
    lines += [{"kind": "teach", "source": f"A loop repeats the same block of code number {i} until the condition is false."} for i in range(30)]
    lines.append({"kind": "check", "source": "Did you understand?"})
    chosen = recap_lines(lines)
    seconds = sum(len(lines[i]["source"]) for i in chosen) / CHARS_PER_SECOND + 0.5 * len(chosen)
    assert chosen == sorted(chosen) and chosen[0] == 1 and 0 not in chosen and len(lines) - 1 not in chosen
    assert 50 < seconds <= 60
    assert recap_lines(lines[:2]) == []


class Answer:
    def __init__(self, body): self.body = body
    def raise_for_status(self): pass
    def json(self): return self.body


def test_logbook_and_google_sheet(client, course, monkeypatch):
    client.post(f"/api/student/lessons/{course['lessons'][0]}/complete", headers=course["s"])
    client.post(f"/api/student/lessons/{course['lessons'][0]}/complete", headers=course["s"])
    task = client.post("/api/teacher/tasks", json={"title": "Teach Loops", "assignee": "Virtual teacher", "due_date": "2026-12-30"},
                       headers=course["t"]).json()
    book = client.get("/api/teacher/logbook", headers=course["t"]).json()
    assert [(e["who"], e["action"]) for e in book["entries"]] == [
        ("Teacher", "Task assigned"), ("Virtual teacher", "Class taught to a student"), ("Teacher", "Course created")]
    assert "Test Student" not in str(book)
    assert book["sheet"]["configured"] is False and book["sheet"]["waiting"] == 3
    assert client.get("/api/teacher/logbook", headers=course["other"]).json()["entries"] == []
    assert client.patch(f"/api/teacher/tasks/{task['id']}", json={"done": True}, headers=course["other"]).status_code == 404

    sent = []
    monkeypatch.setattr(get_settings(), "logbook_sheet_key", "secret")
    monkeypatch.setitem(logbook.sheet, "link", "")

    def fail(url, json, timeout):
        return Answer({"ok": False, "error": "Wrong key"})

    def post(url, json, timeout):
        sent.append(json)
        return Answer({"ok": True, "link": "https://docs.google.com/spreadsheets/d/x"})

    with pytest.raises(RuntimeError, match="Wrong key"):
        logbook.send_new(fail)
    assert logbook.send_new(post) == 4                                 # nothing was lost by the failure
    assert sent[0]["key"] == "secret" and sent[0]["tasks"][0][2:4] == ["Virtual teacher", "Teach Loops"]
    assert logbook.send_new(post) == 0 and len(sent) == 1
    client.patch(f"/api/teacher/tasks/{task['id']}", json={"done": True}, headers=course["t"])
    assert logbook.send_new(post) == 2 and sent[1]["tasks"][0][6] == "Done"
    with SessionLocal() as db:
        assert db.query(LogEntry).filter_by(sent=False).count() == db.query(TeacherTask).filter_by(sent=False).count() == 0


def test_public_introduction(client):
    texts = {}
    for role in ("student", "teacher"):
        for language in ("en", "ta", "te"):
            answer = client.get(f"/api/public/intro/{role}?language={language}").json()
            assert len(answer["lines"]) == 5
            texts[role, language] = answer["title"]
    assert len(set(texts.values())) == 6
    assert client.get("/api/public/intro/admin").status_code == 422
    assert client.get("/api/public/intro/student/speech/0").status_code == 503       # voice switched off in tests
    app.dependency_overrides[get_speech_service] = lambda: lambda text, voice: (b"mp3", [(0, "Hello")])
    try:
        assert client.get("/api/public/intro/student/speech/0").json()["marks"] == [[0, 0]]
        assert client.get("/api/public/intro/student/speech/9").status_code == 404
    finally:
        app.dependency_overrides.pop(get_speech_service)
