"""Lesson generation job and progress polling (M1 integration step 3, M2-P03)."""
import json

import pytest

from app.api.generation import get_llm_call
from app.db.session import SessionLocal
from app.main import app
from app.models import GenerationJob, Lesson
from app.services.lesson_generation import run_generation_job
from app.services.llm_client import LLMBusyError
from tests.conftest import auth_header

SYLLABUS = "UNIT 1: Processes\nProcess states, Context switching\nUNIT 2: Memory\nPaging, Segmentation"


def fake_llm(messages):
    prompt = messages[-1]["content"]
    if "Segmentation" in prompt:
        return "this is not json"                        # one topic fails
    if "activities" in prompt:
        return json.dumps({
            "activities": ["Draw it", "Discuss it", "Explain it"],
            "quiz": [{"question": f"Q{i}?", "options": ["a", "b", "c", "d"], "answer": 1} for i in range(3)],
        })
    topic = prompt.split("Topic:")[1].split("\n")[0].strip()
    return json.dumps({"title": f"Lesson: {topic}", "explanation": f"{topic} explained simply.",
                       "examples": ["Example one.", "Example two."]})


@pytest.fixture
def llm():
    app.dependency_overrides[get_llm_call] = lambda: fake_llm
    yield
    app.dependency_overrides.pop(get_llm_call, None)


def course_with_topics(client, token):
    h = auth_header(token)
    cid = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    client.post(f"/api/teacher/courses/{cid}/syllabus", headers=h, data={"text": SYLLABUS})
    return cid


def test_generate_creates_draft_lessons_and_reports_progress(client, tokens, llm):
    h = auth_header(tokens["teacher"])
    cid = course_with_topics(client, tokens["teacher"])

    r = client.post(f"/api/teacher/courses/{cid}/generate", headers=h)
    assert r.status_code == 202, r.text
    job_id = r.json()["id"]
    assert r.json()["status"] == "queued" and r.json()["total_topics"] == 4

    # TestClient runs the background task before returning, so the job is finished.
    p = client.get(f"/api/teacher/generation-jobs/{job_id}", headers=h).json()
    assert p["status"] == "completed"
    assert (p["done_topics"], p["failed_topics"], p["percent"]) == (3, 1, 100)
    assert "Segmentation" in p["error"]
    assert [s["state"] for s in p["steps"]] == ["done", "done", "done", "done"]

    with SessionLocal() as db:
        lessons = db.query(Lesson).all()
        assert len(lessons) == 3
        content = json.loads(lessons[0].lesson_content)
        assert {"explanation", "examples", "activities", "quiz", "spoken_script"} <= set(content)
        assert all(lesson.approval.status == "draft" for lesson in lessons)

    latest = client.get(f"/api/teacher/courses/{cid}/generation-jobs/latest", headers=h).json()
    assert latest["id"] == job_id

    # Second run only picks up the topic that failed.
    r2 = client.post(f"/api/teacher/courses/{cid}/generate", headers=h)
    assert r2.json()["total_topics"] == 1


def test_generate_errors(client, tokens, llm):
    h = auth_header(tokens["teacher"])
    cid = client.post("/api/teacher/courses", json={"course_name": "Empty"}, headers=h).json()["id"]
    assert client.post(f"/api/teacher/courses/{cid}/generate", headers=h).status_code == 409   # no topics

    cid = course_with_topics(client, tokens["teacher"])
    with SessionLocal() as db:
        db.add(GenerationJob(course_id=cid, teacher_id=1, status="running"))
        db.commit()
    r = client.post(f"/api/teacher/courses/{cid}/generate", headers=h)
    assert r.status_code == 409 and "already running" in r.json()["detail"]


def test_llm_not_configured_returns_503(client, tokens):
    cid = course_with_topics(client, tokens["teacher"])
    r = client.post(f"/api/teacher/courses/{cid}/generate", headers=auth_header(tokens["teacher"]))
    assert r.status_code == 503
    assert "LLM_API_KEY" in r.json()["detail"]


def test_job_ownership_and_roles(client, tokens, llm):
    cid = course_with_topics(client, tokens["teacher"])
    job_id = client.post(f"/api/teacher/courses/{cid}/generate", headers=auth_header(tokens["teacher"])).json()["id"]
    assert client.get(f"/api/teacher/generation-jobs/{job_id}", headers=auth_header(tokens["teacher2"])).status_code == 404
    assert client.get(f"/api/teacher/generation-jobs/{job_id}", headers=auth_header(tokens["student"])).status_code == 403
    assert client.get("/api/teacher/generation-jobs/999", headers=auth_header(tokens["teacher"])).status_code == 404


def test_interrupted_jobs_are_failed_at_startup(client, tokens):
    from app.services.lesson_generation import fail_interrupted_jobs
    cid = course_with_topics(client, tokens["teacher"])
    with SessionLocal() as db:
        db.add(GenerationJob(course_id=cid, teacher_id=1, status="running"))
        db.commit()
    assert fail_interrupted_jobs() == 1
    with SessionLocal() as db:
        assert db.query(GenerationJob).one().status == "failed"


def test_rejected_api_key_stops_the_job_at_once(client, tokens):
    from app.services.llm_client import LLMAuthError
    calls = []

    def bad_key_llm(messages):
        calls.append(1)
        raise LLMAuthError("LLM error 401: the API key was rejected. Check LLM_API_KEY in .env and restart the server")

    app.dependency_overrides[get_llm_call] = lambda: bad_key_llm
    try:
        h = auth_header(tokens["teacher"])
        cid = course_with_topics(client, tokens["teacher"])
        job_id = client.post(f"/api/teacher/courses/{cid}/generate", headers=h).json()["id"]
        p = client.get(f"/api/teacher/generation-jobs/{job_id}", headers=h).json()
        assert p["status"] == "failed" and p["failed_topics"] == 4 and p["done_topics"] == 0
        assert "LLM_API_KEY" in p["error"]
        assert len(calls) == 1          # stopped after the first call
    finally:
        app.dependency_overrides.pop(get_llm_call, None)


def test_generation_waits_for_the_ai_limit_and_goes_on(client, tokens, llm):
    course = course_with_topics(client, tokens["teacher"])
    with SessionLocal() as db:
        job = GenerationJob(course_id=course, teacher_id=1, status="queued", total_topics=4)
        db.add(job)
        db.commit()
        job_id = job.id
    calls, seen = [], []

    def limited(messages):
        calls.append(1)
        if len(calls) in (3, 4):
            raise LLMBusyError(900)
        return fake_llm(messages)

    def sleep(seconds):
        with SessionLocal() as db:
            seen.append((seconds, db.get(GenerationJob, job_id).current_topic))
    run_generation_job(job_id, limited, sleep)
    assert [s for s, _ in seen] == [300.0, 300.0] and "goes on in about 15 minutes" in seen[0][1]
    with SessionLocal() as db:
        job = db.get(GenerationJob, job_id)
        assert (job.status, job.done_topics, job.failed_topics) == ("completed", 3, 1)      # only the bad topic


def test_teacher_chooses_topics_method_and_quiz(client, tokens):
    prompts = []

    def llm(messages):
        prompts.append(messages[-1]["content"])
        if "activities" in prompts[-1]:
            return json.dumps({"activities": ["Draw", "Discuss", "Explain"],
                               "quiz": [{"question": f"Q{i}?", "options": ["a", "b", "c", "d"], "answer": 1} for i in range(5)]})
        return fake_llm(messages)

    app.dependency_overrides[get_llm_call] = lambda: llm
    try:
        h = auth_header(tokens["teacher"])
        cid = course_with_topics(client, tokens["teacher"])
        topics = [t["id"] for u in client.get(f"/api/teacher/courses/{cid}/topics", headers=h).json()["units"] for t in u["topics"]]
        options = {"method": "story", "quiz_questions": 5, "quiz_level": "hard"}
        url = f"/api/teacher/courses/{cid}"
        assert client.get(f"{url}/lesson-options", headers=h).json() == {"method": "standard", "quiz_questions": 3, "quiz_level": "mixed", "own_method": ""}

        r = client.post(f"{url}/generate", json={"topic_ids": topics[:2], "options": options}, headers=h)
        assert r.status_code == 202 and r.json()["total_topics"] == 2
        assert client.get(f"{url}/lesson-options", headers=h).json() == {**options, "own_method": ""}
        assert "one short story" in prompts[0]
        assert "exactly 5 multiple-choice questions" in prompts[1] and "All questions are hard" in prompts[1]
        with SessionLocal() as db:
            lessons = db.query(Lesson).all()
            assert sorted(l.topic_id for l in lessons) == topics[:2]
            assert len(json.loads(lessons[0].lesson_content)["quiz"]) == 5
            lesson_id = lessons[0].id

        assert client.post(f"{url}/generate", json={"topic_ids": topics[:1]}, headers=h).status_code == 409   # has a lesson
        assert client.post(f"{url}/generate", json={"options": {"quiz_questions": 11}}, headers=h).status_code == 422
        prompts.clear()
        assert client.post(f"/api/teacher/lessons/{lesson_id}/regenerate", headers=h).status_code == 200
        assert "one short story" in prompts[0]          # the choice also holds for Regenerate
    finally:
        app.dependency_overrides.pop(get_llm_call, None)
