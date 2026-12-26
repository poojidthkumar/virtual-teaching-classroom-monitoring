"""Third review: combine, own teaching method, database console and library."""
import json

import pytest
import requests

from app.db.session import SessionLocal
from app.models import Course, Lesson, LessonApproval, LessonReference, Topic
from app.services import library
from app.services.official_sites import check_official
from app.services.teaching_methods import LessonOptions
from tests.conftest import auth_header


@pytest.fixture
def os_course(client, tokens):
    h = auth_header(tokens["teacher"])
    course = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    units = client.post(f"/api/teacher/courses/{course}/syllabus", data={"text": "UNIT I Basics\nPaging, Segmentation, Swapping\nUNIT II More\nThreads"},
                        headers=h).json()["units"]
    return {"h": h, "id": course, "topics": {t["topic_name"]: t["id"] for u in units for t in u["topics"]}, "url": f"/api/teacher/courses/{course}/topics/combine"}


def add_lesson(topic_id, title, status="draft"):
    package = {"explanation": f"About {title}.", "examples": [f"{title} example"], "activities": [], "spoken_script": f"{title} speech", "objectives": [],
               "quiz": [{"question": f"What is {title}?", "options": ["a", "b", "c", "d"], "answer": 1}]}
    with SessionLocal() as db:
        teacher = db.get(Course, db.get(Topic, topic_id).course_id).teacher_id
        lesson = Lesson(topic_id=topic_id, lesson_title=title, lesson_content=json.dumps(package))
        lesson.approval = LessonApproval(teacher_id=teacher, status=status)
        db.add(lesson)
        db.commit()
        return lesson.id


def test_combine_topics(client, tokens, os_course):
    t = os_course["topics"]
    body = {"topic_ids": [t["Paging"], t["Segmentation"]], "name": "Paging"}         # the name of a removed or kept topic may be used
    answer = client.post(os_course["url"], json=body, headers=os_course["h"])
    assert answer.status_code == 200, answer.text
    assert answer.json()["topic_count"] == 3
    with SessionLocal() as db:
        topic = db.get(Topic, t["Paging"])
        assert "Explain Segmentation" in topic.learning_objectives and "Explain Paging" in topic.learning_objectives
    for wrong, code in (({"topic_ids": [t["Paging"]], "name": "Memory"}, 422), ({"topic_ids": [t["Paging"], 9999], "name": "Memory"}, 404),
                        ({"topic_ids": [t["Paging"], t["Paging"]], "name": "Memory"}, 422), ({"topic_ids": [t["Paging"], t["Swapping"]], "name": "threads"}, 409)):
        assert client.post(os_course["url"], json=wrong, headers=os_course["h"]).status_code == code
    assert client.post(os_course["url"], json={"topic_ids": [t["Paging"], t["Swapping"]], "name": "Memory"}, headers=auth_header(tokens["teacher2"])).status_code == 404


def test_combine_lessons(client, os_course):
    t = os_course["topics"]
    first, second = add_lesson(t["Paging"], "Paging"), add_lesson(t["Segmentation"], "Segmentation", "rejected")
    with SessionLocal() as db:
        db.add(LessonReference(lesson_id=second, kind="link", title="Docs", url="https://www.python.org/"))
        db.commit()
    mixed = {"topic_ids": [t["Paging"], t["Swapping"]], "name": "Memory"}
    assert client.post(os_course["url"], json=mixed, headers=os_course["h"]).status_code == 409
    assert client.post(os_course["url"], json={"topic_ids": [t["Paging"], t["Segmentation"]], "name": "Memory"}, headers=os_course["h"]).status_code == 200
    lesson = client.get(f"/api/teacher/lessons/{first}", headers=os_course["h"]).json()
    assert lesson["lesson_title"] == "Memory" and lesson["status"] == "draft"
    assert lesson["content"]["explanation"] == "About Paging.\n\nAbout Segmentation." and len(lesson["content"]["quiz"]) == 2
    with SessionLocal() as db:
        assert db.get(Lesson, second) is None and db.query(LessonReference).one().lesson_id == first
    add_lesson(t["Swapping"], "Swapping", "approved")
    assert client.post(os_course["url"], json=mixed, headers=os_course["h"]).status_code == 409


def test_own_teaching_method(client, os_course):
    from app.api.generation import get_llm_call
    from app.main import app

    prompts = []
    app.dependency_overrides[get_llm_call] = lambda: lambda messages: prompts.append(messages[-1]["content"]) or "not json"
    url = f"/api/teacher/courses/{os_course['id']}"
    try:
        empty = {"options": {"method": "own", "own_method": "  "}}
        assert client.post(f"{url}/generate", json=empty, headers=os_course["h"]).status_code == 422
        own = {"options": {"method": "own", "own_method": "Compare every idea with cricket."}, "topic_ids": [os_course["topics"]["Paging"]]}
        assert client.post(f"{url}/generate", json=own, headers=os_course["h"]).status_code == 202
    finally:
        app.dependency_overrides.clear()
    assert prompts and all("Compare every idea with cricket." in p for p in prompts)
    saved = client.get(f"{url}/lesson-options", headers=os_course["h"]).json()
    assert saved["method"] == "own" and saved["own_method"] == "Compare every idea with cricket."
    assert LessonOptions("own").with_method(print) is print


T = "/api/admin/tables"


def test_console_reads_and_writes_every_table(client, tokens, os_course):
    admin = auth_header(tokens["admin"])
    tables = client.get(T, headers=admin).json()
    assert "users" not in [t["name"] for t in tables] and len(tables) >= 20
    for t in tables:
        assert client.get(f"{T}/{t['name']}/rows?search=a", headers=admin).status_code == 200, t["name"]
        for role in ("teacher", "student"):
            assert client.get(f"{T}/{t['name']}/rows", headers=auth_header(tokens[role])).status_code == 403
    assert client.get(f"{T}/users/rows", headers=admin).status_code == 404

    made = client.post(f"{T}/topics/rows", json={"course_id": os_course["id"], "unit_name": "Unit 3", "topic_name": "Files"}, headers=admin)
    assert made.status_code == 201
    row = f"{T}/topics/rows/{made.json()['id']}"
    assert client.patch(row, json={"topic_name": "File systems"}, headers=admin).json()["topic_name"] == "File systems"
    assert client.get(f"{T}/topics/rows?search=file sys", headers=admin).json()["total"] == 1
    assert client.delete(row, headers=admin).status_code == 204 and client.get(row, headers=admin).status_code == 404
    assert client.delete(f"{T}/courses/rows/{os_course['id']}", headers=admin).status_code == 204
    with SessionLocal() as db:
        assert db.query(Topic).count() == 0


def test_console_refuses_wrong_values(client, tokens, os_course):
    admin, cid = auth_header(tokens["admin"]), os_course["id"]
    lesson = add_lesson(os_course["topics"]["Paging"], "Paging")
    course = f"{T}/courses/rows/{cid}"
    for path, body, code in (
        (course, {"id": 5}, 422), (course, {"nothing": 5}, 422), (course, {"syllabus_status": "lost"}, 422), (course, {"course_name": " "}, 422),
        (course, {"course_name": "x" * 151}, 422), (course, {"course_name": 7}, 422), (course, {"teacher_id": 999}, 409), (course, {"teacher_id": None}, 422),
        (f"{T}/lessons/rows/{lesson}", {"lesson_content": '{"quiz": "none"}'}, 422), (f"{T}/lessons/rows/{lesson}", {"lesson_content": "[1]"}, 422),
    ):
        assert client.patch(path, json=body, headers=admin).status_code == code, body
    assert client.post(f"{T}/topics/rows", json={"course_id": cid, "unit_name": "U", "topic_name": "Paging"}, headers=admin).status_code == 409
    assert client.post(f"{T}/topics/rows", json={"course_id": cid}, headers=admin).status_code == 422
    bad = {"lesson_id": lesson, "kind": "link", "title": "X", "url": "javascript:alert(1)"}
    assert client.post(f"{T}/lesson_references/rows", json=bad, headers=admin).status_code == 422
    assert client.post(f"{T}/course_looks/rows", json={"course_id": cid, "cover_file": "../../.env"}, headers=admin).status_code == 422
    approval = client.get(f"{T}/approval_status/rows", headers=admin).json()["rows"][0]["id"]
    assert client.patch(f"{T}/approval_status/rows/{approval}", json={"status": "approved"}, headers=admin).json()["approved_at"]


def test_delete_account(client, tokens, os_course):
    admin = auth_header(tokens["admin"])
    ids = {u["email"]: u["id"] for u in client.get("/api/admin/users", headers=admin).json()["users"]}
    assert client.delete(f"/api/admin/users/{ids['teacher@test.com']}", headers=admin).status_code == 409
    assert client.delete(f"/api/admin/users/{ids['admin@test.com']}", headers=admin).status_code == 409
    assert client.delete(f"/api/admin/users/{ids['student@test.com']}", headers=admin).status_code == 204
    assert client.get("/api/auth/me", headers=auth_header(tokens["student"])).status_code == 401


PAGE = """<a href="/">← Reading Room</a><h1>All documents</h1><ul>
<li><a href="https://reading-room-12229.web.app/d/numpy-dmxx.html">Numpy &amp; Arrays</a><br><small>Notes · 19 pages</small></li>
<li><a class="x" href="/d/one.html"><b>One</b></a> <span>Course</span> · <span>1 page</span></li>
<li><a href="/privacy.html">Privacy</a></li></ul>"""


class Answer:
    def __init__(self, text):
        self.content = text.encode()

    def raise_for_status(self):
        pass


def test_library(client, tokens, monkeypatch):
    library.forget()
    documents, live = library.documents(lambda *a, **k: Answer(PAGE))
    assert live and [d["title"] for d in documents] == ["Numpy & Arrays", "One"]
    assert documents[0] == {"title": "Numpy & Arrays", "category": "Notes", "pages": 19, "url": "https://reading-room-12229.web.app/d/numpy-dmxx.html"}

    def offline(*_, **__):
        raise requests.ConnectionError
    assert library.documents(offline) == (documents, True)          # still fresh
    library.forget()
    monkeypatch.setattr(library, "documents", lambda get=offline, real=library.documents: real(get))
    assert client.get("/api/library").status_code == 401
    answer = client.get("/api/library", headers=auth_header(tokens["student"])).json()
    assert answer["live"] is False and len(answer["documents"]) == 22
    library.forget()
    assert library.documents(lambda *a, **k: Answer("<p>changed</p>"))[1] is False
    assert check_official("https://reading-room-12229.web.app/d/numpy.html")
    with pytest.raises(ValueError):
        check_official("https://other-site.web.app/d/numpy.html")
    library.forget()
