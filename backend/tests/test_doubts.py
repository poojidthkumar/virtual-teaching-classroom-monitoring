"""Doubts of students: AI answer, voice and report (M2-G07, M2-N07)."""
import json
from datetime import datetime, timedelta, timezone

import pytest
import requests

from app.api.doubts import MAX_PER_MINUTE, get_doubt_llm
from app.api.student_learning import get_speech_service
from app.db.session import SessionLocal
from app.main import app
from app.models import Enrollment, Lesson, LessonApproval, Question, Topic, User
from app.services.doubts import language_of
from app.services.llm_client import LLMAuthError, LLMBusyError
from app.services.manners import INSTRUCTIONS
from app.services.translation import split_sentences
from tests.conftest import auth_header

ANSWER = "A page is a block of a program. It is like one page of a book. The system loads only the pages it needs."
TAMIL = "Page-னா program-ஓட ஒரு சின்ன பகுதி. ஒரு book-ல இருக்குற page மாதிரி தான் இது."


def steps(answer, english=None, **more):
    """The JSON of the AI, one step for each sentence."""
    said = split_sentences(answer)
    return json.dumps({"steps": [{"say": s, "english": e} for s, e in zip(said, english or said)], **more}, ensure_ascii=False)


@pytest.fixture
def asked():
    """Messages the fake AI got; its answer can be changed with asked.say."""
    class Asked(list):
        say = steps(ANSWER)
    calls = Asked()

    def fake(messages):
        calls.append(messages)
        if isinstance(calls.say, Exception):
            raise calls.say
        return calls.say
    app.dependency_overrides[get_doubt_llm] = lambda: fake
    app.dependency_overrides[get_speech_service] = lambda: lambda text, voice: (f"{voice}|{text}".encode(), [])
    yield calls
    app.dependency_overrides.clear()


@pytest.fixture
def lesson(client, tokens):
    h = auth_header(tokens["teacher"])
    course = client.post("/api/teacher/courses", json={"course_name": "Operating Systems"}, headers=h).json()["id"]
    with SessionLocal() as db:
        rows = [Lesson(topic=Topic(course_id=course, unit_name="Unit 3", topic_name=name), lesson_title=name,
                       lesson_content=json.dumps({"explanation": f"{name} splits memory into blocks.", "examples": ["A book has pages."]}),
                       approval=LessonApproval(teacher_id=1, status=status)) for name, status in (("Paging", "approved"), ("Secret", "draft"))]
        db.add_all(rows)
        db.add(Enrollment(course_id=course, student_id=db.query(User).filter_by(role="student").one().id))
        db.commit()
        return {"course": course, "id": rows[0].id, "draft": rows[1].id, "t": h, "s": auth_header(tokens["student"])}


def ask(client, lesson, **more):
    return client.post("/api/doubt/ask", json={"lesson_id": lesson["id"], "question": "What is a page?", **more}, headers=lesson["s"])


def test_answer_is_made_from_the_lesson_and_stored(client, lesson, asked):
    r = ask(client, lesson, question="  What   is a page? ", sentence="Paging splits memory into blocks.")
    assert r.status_code == 201 and r.json()["question"] == "What is a page?" and len(r.json()["sentences"]) == 3
    system, user = asked[0]
    assert "Paging splits memory" in system["content"] and "stopped at this sentence" in system["content"]
    assert user == {"role": "user", "content": "What is a page?"}           # never mixed with the rules
    report = client.get("/api/reports", headers=lesson["t"])
    doubt = report.json()["doubts"][0]
    assert (doubt["course"], doubt["topic"], doubt["answer"], doubt["session_id"]) == ("Operating Systems", "Paging", ANSWER, None)
    assert "Test Student" not in report.text


def test_doubt_belongs_to_the_running_class(client, lesson, asked):
    session = client.post("/api/sessions", json={"course_id": lesson["course"]}, headers=lesson["t"]).json()["id"]
    ask(client, lesson)
    assert client.get("/api/reports", headers=lesson["t"]).json()["doubts"][0]["session_id"] == str(session)
    client.patch(f"/api/sessions/{session}", json={"ended": True}, headers=lesson["t"])
    ask(client, lesson)
    assert client.get("/api/reports", headers=lesson["t"]).json()["doubts"][0]["session_id"] is None


def test_language_and_voice(client, lesson, asked):
    asked.say = steps(TAMIL, ["A page is a part of a program.", "It is like a page of a book."], question="Page-னா என்ன?")
    r = ask(client, lesson, language="ta").json()
    assert r["question"] == "Page-னா என்ன?" and r["meanings"][1] == "It is like a page of a book." and len(r["sentences"]) == 2
    assert "Tamil" in asked[0][0]["content"] and language_of(TAMIL) == "ta" and language_of(ANSWER) == "en"
    voice = client.get(f"/api/doubt/{r['id']}/speech/1?voice=female", headers=lesson["s"])
    assert voice.status_code == 200
    assert client.get(f"/api/doubt/{r['id']}/speech/9", headers=lesson["s"]).status_code == 404
    assert client.get(f"/api/doubt/{r['id']}/speech/0", headers=lesson["t"]).status_code == 403
    r = ask(client, lesson, language="te").json()                              # asked again; at the end better than no answer
    assert r["answer"] == TAMIL and r["language"] == "ta" and len(asked) == 4


@pytest.mark.parametrize("problem,code,word", [
    (LLMBusyError(600), 503, "10 minutes"), (LLMAuthError("secret-key"), 503, "not set up"), (requests.ConnectionError("https://secret-key"), 503, "internet"),
    (RuntimeError("secret-key"), 502, "other words"), ("{no json", 502, "other words"), ('{"steps": []}', 502, "other words"), ('{"steps": [{"say": 5}]}', 502, "other words"),
])
def test_without_an_answer_the_doubt_is_kept_for_the_teacher(client, lesson, asked, problem, code, word):
    asked.say = problem
    r = ask(client, lesson)
    assert r.status_code == code and word in r.json()["detail"] and "saved for your teacher" in r.json()["detail"] and "secret-key" not in r.text
    assert client.get("/api/reports", headers=lesson["t"]).json()["doubts"][0]["answer"] is None


def test_next_doubt_follows_the_last_one(client, lesson, asked, tokens):
    first = ask(client, lesson).json()
    ask(client, lesson, question="Explain it again", previous_id=first["id"])
    assert [m["role"] for m in asked[1]] == ["system", "user", "user"] and ANSWER in asked[1][1]["content"]
    ask(client, lesson, question="Explain it again", previous_id=999)
    assert len(asked[2]) == 2


@pytest.mark.parametrize("text", ["fuck you", "F.U.C.K", "fuuuuck", "f u c k", "f***", "sh1t", "shut up teacher", "you idiot", "லூசு மாதிரி பேசாத", "ஒத்தா!", "వెధవ"])
def test_rude_words_get_an_instruction_and_are_not_stored(client, lesson, asked, text):
    r = ask(client, lesson, question=text)
    assert r.status_code == 201 and r.json()["respectful"] is False and r.json()["id"] is None and asked == []
    assert client.post("/api/doubt/check", json={"text": text}, headers=lesson["s"]).json() == {"respectful": False}
    assert client.get("/api/reports", headers=lesson["t"]).json()["doubts"] == []


@pytest.mark.parametrize("text", ["How to kill a process?", "Is this a stupid question?", "What is an assembly class?", "What is **kwargs and *args?", "a b c d are variables?",
                                  "Why is 5 * 3 ** 2 not 225?", "Zombie process-னா என்ன?", "முட்டாள்தனமான கேள்வியா?", "What is a shitake parser?"])
def test_normal_questions_are_not_blocked(client, lesson, asked, text):
    assert ask(client, lesson, question=text).json()["respectful"] is True and len(asked) == 1


def test_ai_judges_the_rest(client, lesson, asked):
    long = "A boy in my class says shut up to me every day and I feel very sad"
    assert ask(client, lesson, question=long).json()["respectful"] is True and len(asked) == 1       # a report, not an insult
    asked.say = json.dumps({"respectful": False})
    assert ask(client, lesson, question="You are a useless donkey").json()["respectful"] is False
    assert len(client.get("/api/reports", headers=lesson["t"]).json()["doubts"]) == 1


def test_instructions_are_spoken_in_three_languages(client, lesson, asked):
    for name, texts in INSTRUCTIONS.items():
        assert len({len(split_sentences(t)) for t in texts.values()}) == 1, name
        for language in ("en", "ta", "te"):
            parts = client.get(f"/api/doubt/say/{name}?language={language}", headers=lesson["s"]).json()
            assert " ".join(p["text"] for p in parts) == texts[language] and parts[0]["speech"]["audio"]
    assert client.get("/api/doubt/say/nothing", headers=lesson["s"]).status_code == 404


@pytest.mark.parametrize("raw", [ANSWER, "```json\n" + steps(ANSWER) + "\n```", steps(ANSWER)[:-20], json.dumps({"steps": split_sentences(ANSWER)})])
def test_answer_is_used_in_every_format(client, lesson, asked, raw):
    first = ask(client, lesson).json()["id"]
    asked.say = raw
    r = ask(client, lesson, question="Why?", previous_id=first)
    assert r.status_code == 201 and r.json()["answer"].startswith("A page is a block") and len(asked) == 2


def test_many_doubts_one_after_the_other(client, lesson, asked):
    last = None
    with SessionLocal() as db:                      # 200 doubts earlier today do not matter
        student = db.query(User).filter_by(role="student").one().id
        db.add_all(Question(lesson_id=lesson["id"], student_id=student, question_text="Why?", asked_at=datetime.now(timezone.utc) - timedelta(minutes=5)) for _ in range(200))
        db.commit()
    for n in range(MAX_PER_MINUTE):
        r = ask(client, lesson, question=f"Doubt number {n}?", previous_id=last)
        assert r.status_code == 201
        last = r.json()["id"]


def test_same_doubt_again_after_a_problem_is_one_line(client, lesson, asked):
    good, asked.say = asked.say, LLMBusyError(60)
    assert ask(client, lesson).status_code == 503
    asked.say = good
    assert ask(client, lesson).status_code == 201
    assert [d["answer"] for d in client.get("/api/reports", headers=lesson["t"]).json()["doubts"]] == [ANSWER]


def test_access_and_limits(client, tokens, lesson, asked):
    assert ask(client, {**lesson, "id": lesson["draft"]}).status_code == 404
    for question in ("  a ", "x" * 501):
        assert ask(client, lesson, question=question).status_code == 422
    assert client.post("/api/doubt/ask", json={"lesson_id": lesson["id"], "question": "What?"}).status_code == 401
    assert ask(client, {**lesson, "s": lesson["t"]}).status_code == 403
    assert asked == []
    assert client.get("/api/reports", headers=auth_header(tokens["teacher2"])).json()["doubts"] == []
    with SessionLocal() as db:
        student = db.query(User).filter_by(role="student").one().id
        db.add_all(Question(lesson_id=lesson["id"], student_id=student, question_text="Why?", asked_at=datetime.now(timezone.utc)) for _ in range(MAX_PER_MINUTE))
        db.commit()
    assert ask(client, lesson).status_code == 429 and asked == []
