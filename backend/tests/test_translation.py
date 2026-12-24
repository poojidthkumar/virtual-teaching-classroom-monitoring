"""Tamil and Telugu lesson scripts for the virtual teacher. No real LLM is called."""
import json
import time

import pytest

from app.api.student_learning import get_translation_llm
from app.db.session import SessionLocal
from app.main import app
from app.models import Lesson, LessonApproval, Topic
from app.services.llm_client import LLMAuthError, LLMBusyError
from app.services.teaching import PHRASES, lesson_script
from app.services.translation import _BOOK_TAMIL, LANGUAGES, split_sentences, translate_script
from app.services.translation_queue import TranslationQueue, translations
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
    script = [s for s in body["sentences"] if s["kind"] in ("topic", "teach", "example")]
    assert [s["source"] for s in script] == split_sentences(SCRIPT)
    assert script[5]["text"] == "உதாரணம் 1. த A music player runs."
    assert [s["kind"] for s in body["sentences"]] == [
        "greet", "topic", "listen", "teach", "teach", "teach", "teach", "link", "example", "example", "check"]
    assert len(fake.calls) == 1                                   # one request for the lesson
    assert get(client, tokens, lesson[0]).json() == body and len(fake.calls) == 1      # stored
    assert get(client, tokens, lesson[0], "te").json()["sentences"][9]["text"].startswith("ఉదాహరణ 2. ")


def test_only_approved_lessons_and_known_languages(client, tokens, lesson, use_llm):
    fake = use_llm(FakeLLM())
    assert get(client, tokens, lesson[1]).status_code == 404      # draft
    assert get(client, tokens, lesson[0], "fr").status_code == 422
    assert fake.calls == []


def test_bad_answers_are_retried_then_reported(client, tokens, lesson, use_llm):
    english = json.dumps({"sentences": ["a", "b", "c", "d"]})
    use_llm(FakeLLM(["not json"] * 30))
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


def test_english_lines_of_the_opened_lesson(client, tokens, lesson):
    lines = client.get(f"/api/student/lessons/{lesson[0]}", headers=auth_header(tokens["student"])).json()["lines"]
    assert lines[0]["text"].startswith("Hello everyone") and lines[1]["kind"] == "topic"
    assert all(line["source"] == line["text"] for line in lines)
    assert "close" not in [line["kind"] for line in lines]        # this lesson has no activities or quiz


def test_fixed_phrases_exist_in_every_language():
    for kind, texts in PHRASES.items():
        assert set(texts) == {"en", *LANGUAGES}, kind
        for code, (_, first, last, _) in LANGUAGES.items():
            assert any(first <= letter <= last for letter in texts[code]), (kind, code)


def test_translations_are_prepared_after_approval(client, tokens, lesson, use_llm, monkeypatch):
    queued = []
    monkeypatch.setattr("app.api.lesson_review.queue_translations", lambda lesson_id, llm: queued.append(lesson_id))
    assert client.post(f"/api/teacher/lessons/{lesson[1]}/approve", headers=auth_header(tokens["teacher"])).status_code == 200
    assert queued == [lesson[1]]
    for language in LANGUAGES:
        translations.submit(lesson[1], language, FakeLLM())
        translations.wait(lesson[1], language, 5)
    fake = use_llm(FakeLLM())
    for language in LANGUAGES:
        assert get(client, tokens, lesson[1], language).status_code == 200
    assert fake.calls == []                                       # nothing left to translate


def test_limit_is_waited_out_and_the_student_is_told(client, tokens, lesson, use_llm, monkeypatch):
    """The free AI limit is reached: the page gets an answer at once, and the lesson becomes ready later."""
    pauses = []
    monkeypatch.setattr(translations, "_rest", lambda seconds: pauses.append(seconds) or 0.6)
    fake = use_llm(FakeLLM([LLMBusyError(420)]))
    first = get(client, tokens, lesson[0])
    body = first.json()
    assert first.status_code == 202 and body["ready"] is False and body["sentences"] == []
    assert "AI limit is reached" in body["message"] and pauses == [420]
    translations._changed.acquire()
    translations._changed.wait_for(lambda: not translations._waiting and not translations._working, 5)
    translations._changed.release()
    calls = len(fake.calls)
    second = get(client, tokens, lesson[0])
    assert second.status_code == 200 and second.json()["ready"] and second.json()["sentences"]
    assert len(fake.calls) == calls


def test_students_come_first_and_parts_are_kept(client, lesson):
    order = []

    class Recorder(TranslationQueue):
        def translate(self, lesson_id, language, llm_call):
            order.append((lesson_id, language))
    queue = Recorder(rest=lambda seconds: seconds)
    queue._rest_until = time.monotonic() + 100                                   # hold the worker while filling the queue
    for n in (1, 2, 3):
        queue.submit(n, "ta", None, 2)
    queue.submit(9, "te", None, 0)
    queue.submit(3, "ta", None, 0)                                 # already waiting: moves to the front
    assert queue.waiting({3, 9}) == 2
    with queue._changed:
        queue._rest_until = 0
        queue._changed.notify_all()
    queue.wait(2, "ta", 5)
    assert order == [(9, "te"), (3, "ta"), (1, "ta"), (2, "ta")]

    done, long_script = {}, " ".join(f"Sentence number {n} is here." for n in range(15))
    with pytest.raises(LLMBusyError):
        translate_script(FakeLLM([json.dumps({"sentences": ["த"] * 10}), LLMBusyError(5)]), long_script, "ta", done)
    fake = FakeLLM()
    assert len(translate_script(fake, long_script, "ta", done)) == 15 and len(fake.calls) == 1


def test_unusable_big_answer_is_split(client):
    fake = FakeLLM(["bad", "bad"])
    assert len(translate_script(fake, SCRIPT, "ta")) == 7 and len(fake.calls) == 4


def test_teacher_sees_how_many_lessons_are_ready(client, tokens, lesson, use_llm):
    use_llm(FakeLLM())
    course = client.get("/api/teacher/courses", headers=auth_header(tokens["teacher"])).json()[0]["id"]
    def status():
        return client.get(f"/api/teacher/courses/{course}/translations", headers=auth_header(tokens["teacher"])).json()
    assert status() == {"approved": 1, "tamil": 0, "telugu": 0, "waiting": 0, "message": ""}
    get(client, tokens, lesson[0])
    assert status()["tamil"] == 1 and status()["telugu"] == 0


def test_book_tamil_is_asked_again_in_spoken_tamil():
    book, spoken = (json.dumps({"sentences": [s]}, ensure_ascii=False) for s in
                    ("இது நினைவகத்தை பயன்படுத்துகிறது.", "இது memory-அ use பண்ணும்."))
    fake = FakeLLM([book, spoken])
    assert translate_script(fake, "It uses memory.", "ta")[0]["text"] == "இது memory-அ use பண்ணும்."
    assert "pechu thamizh" in fake.calls[0][0]["content"] and "textbook" in fake.calls[1][-1]["content"]
    # Still book Tamil, or a broken second answer: the correct first answer is kept.
    for second in (book, "not json"):
        assert "பயன்படுத்துகிறது" in translate_script(FakeLLM([book, second]), "It uses memory.", "ta")[0]["text"]


def test_fixed_tamil_phrases_are_spoken_tamil():
    assert not [kind for kind, texts in PHRASES.items() if _BOOK_TAMIL.search(texts["ta"])]


def test_a_translation_that_lost_words_is_asked_again():
    source = "Every time you start a new block, you increase the indent, and you decrease it when the block ends."
    full = "புதுசா ஒரு block ஆரம்பிக்கும்போது உள்ள தள்ளி எழுதணும், block முடிஞ்சதும் பழைய இடத்துக்கே வரணும்."
    fake = FakeLLM([json.dumps({"sentences": [s]}, ensure_ascii=False) for s in ("Block தான்.", full)])
    assert translate_script(fake, source, "ta")[0]["text"] == full
    assert "lost part of the meaning" in fake.calls[1][-1]["content"]


def test_symbols_lost_by_older_scripts_come_back():
    content = {"explanation": "A comment starts with (#).", "examples": ["Write `# note`."],
               "spoken_script": "Today's lesson is Comments. A comment starts with (). Example 1. Write note."}
    old = Lesson(lesson_title="Comments", lesson_content=json.dumps(content))
    assert "(#)" in lesson_script(old) and "Write # note." in lesson_script(old)
    content["spoken_script"] = "Today's lesson is Comments. My own words."
    assert lesson_script(Lesson(lesson_title="C", lesson_content=json.dumps(content))) == content["spoken_script"]
