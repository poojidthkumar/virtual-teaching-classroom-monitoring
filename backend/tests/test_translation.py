"""Tamil and Telugu lesson scripts for the virtual teacher. No real LLM is called."""
import json

import pytest

from app.api.student_learning import get_translation_llm
from app.db.session import SessionLocal
from app.main import app
from app.models import Lesson, LessonApproval, Topic
from app.services.llm_client import LLMAuthError
from app.services.translation import split_sentences, translate_script
from tests.conftest import auth_header

SCRIPT = ("Today's lesson is Processes. A process is a running program, e.g. a browser. It needs memory. It uses the CPU. "
          "It can wait. Example 1. A music player runs. Example 2. A game runs!")
LETTER = {"Tamil": "த", "Telugu": "త"}


class FakeLLM:
    def __init__(self, answers=None):
        self.calls, self.answers = [], list(answers or [])

    def __call__(self, messages):
        self.calls.append(messages)
        if self.answers:
            answer = self.answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer
        language = "Tamil" if "Tamil" in messages[0]["content"] else "Telugu"
        items = json.loads(messages[1]["content"])["sentences"]
        return "```json\n" + json.dumps({"sentences": [f"{LETTER[language]} {s}" for s in items]}) + "\n```"


@pytest.fixture
def lesson(client, tokens):
    h = auth_header(tokens["teacher"])
    course = client.post("/api/teacher/courses", json={"course_name": "OS"}, headers=h).json()["id"]
    ids = []
    with SessionLocal() as db:
        for status in ("approved", "draft"):
            row = Lesson(topic=Topic(course_id=course, unit_name="U1", topic_name=status), lesson_title=status,
                         lesson_content=json.dumps({"explanation": "Text here", "spoken_script": SCRIPT}))
            row.approval = LessonApproval(teacher_id=1, status=status)
            db.add(row)
            db.flush()
            ids.append(row.id)
        db.commit()
    client.post(f"/api/student/courses/{course}/enroll", headers=auth_header(tokens["student"]))
    return ids


@pytest.fixture
def use_llm():
    def install(fake):
        app.dependency_overrides[get_translation_llm] = lambda: fake
        return fake
    yield install
    app.dependency_overrides.pop(get_translation_llm, None)


def get(client, tokens, lesson_id, language="ta"):
    return client.get(f"/api/student/lessons/{lesson_id}/translation?language={language}",
                      headers=auth_header(tokens["student"]))


def test_split_sentences():
    assert split_sentences(SCRIPT) == [
        "Today's lesson is Processes.", "A process is a running program, e.g. a browser.", "It needs memory.",
        "It uses the CPU.", "It can wait.", "Example 1. A music player runs.", "Example 2. A game runs!"]
    assert split_sentences("  ") == []


def test_translation_is_made_once_and_keeps_the_order(client, tokens, lesson, use_llm):
    fake = use_llm(FakeLLM())
    body = get(client, tokens, lesson[0]).json()
    assert [s["source"] for s in body["sentences"]] == split_sentences(SCRIPT)
    assert body["sentences"][5]["text"] == "உதாரணம் 1. த A music player runs."
    assert len(fake.calls) == 2                                   # 7 sentences in groups of 4
    assert get(client, tokens, lesson[0]).json() == body and len(fake.calls) == 2      # stored
    assert get(client, tokens, lesson[0], "te").json()["sentences"][6]["text"].startswith("ఉదాహరణ 2. ")


def test_only_approved_lessons_and_known_languages(client, tokens, lesson, use_llm):
    fake = use_llm(FakeLLM())
    assert get(client, tokens, lesson[1]).status_code == 404      # draft
    assert get(client, tokens, lesson[0], "fr").status_code == 422
    assert fake.calls == []


def test_bad_answers_are_retried_then_reported(client, tokens, lesson, use_llm):
    short, english = '{"sentences": ["த"]}', json.dumps({"sentences": ["a", "b", "c", "d"]})
    use_llm(FakeLLM(["not json", short]))
    r = get(client, tokens, lesson[0])
    assert r.status_code == 502 and "try again" in r.json()["detail"]
    use_llm(FakeLLM([english]))                                   # second attempt is good
    assert get(client, tokens, lesson[0]).status_code == 200


def test_rejected_api_key(client, tokens, lesson, use_llm):
    use_llm(FakeLLM([LLMAuthError("the API key was rejected")]))
    assert get(client, tokens, lesson[0]).status_code == 503


def test_group_must_be_in_the_language():
    with pytest.raises(ValueError, match="not in Telugu"):
        translate_script(FakeLLM([json.dumps({"sentences": ["த"]})] * 2), "One sentence.", "te")
