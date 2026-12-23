"""
Offline tests for the lesson services (audit item #4). No API key needed.
Run from the backend folder: python -m pytest tests
"""
import json

import pytest

from app.services.activities_quiz import generate_lesson_package, validate_activities_quiz
from app.services.lesson_plan import generate_plan, validate_plan
from app.services.regenerate import regenerate_topic
from app.services.spoken_script import build_classroom_script, build_spoken_script, check_script_length, clean_for_speech
from app.services.validation_retry import call_with_retry, check_schema

GOOD_PLAN = {
    "title": "Variables in Python",
    "explanation": "A variable is a name that stores a value. Python creates it when you assign it.",
    "examples": ["A game stores the score in a variable.", "An app stores a student name."],
}
QUESTION = {"question": "Which word stores a value?", "options": ["Variable", "Loop", "Module", "Comment"], "answer": 0}
GOOD_ACT = {
    "activities": ["Write one variable.", "Store two numbers.", "Change a value and print it."],
    "quiz": [QUESTION, dict(QUESTION), dict(QUESTION)],
}
NEW_PLAN = {
    "title": "Loops (fresh)",
    "explanation": "A loop runs the same instructions again until a condition changes.",
    "examples": ["Playing a song on repeat", "Checking every item in a cart"],
}


def make_llm(responses):
    it = iter(responses)
    return lambda messages: next(it)


def test_good_plan_is_valid():
    assert validate_plan(GOOD_PLAN) == []


def test_generate_plan_returns_plan():
    plan = generate_plan(lambda m: json.dumps(GOOD_PLAN), "Python", "Unit 1", "Variables", ["Declare"])
    assert plan["title"] == "Variables in Python"


def test_generate_plan_rejects_non_json():
    with pytest.raises(ValueError):
        generate_plan(lambda m: "Sure, here it is", "Python", "Unit 1", "Variables", [])


def test_activities_quiz_valid():
    assert validate_activities_quiz(GOOD_ACT) == []


def test_activities_quiz_flags_three_options():
    bad = json.loads(json.dumps(GOOD_ACT))
    bad["quiz"][0]["options"] = ["a", "b", "c"]
    assert any("4 options" in e for e in validate_activities_quiz(bad))


def test_package_combines_plan_and_activities():
    llm = make_llm([json.dumps(GOOD_PLAN), json.dumps(GOOD_ACT)])
    pkg = generate_lesson_package(llm, "Python", "Unit 1", "Variables", ["Declare"])
    assert pkg["title"] == "Variables in Python"
    assert len(pkg["quiz"]) == 3


def test_retry_after_bad_json_then_succeeds():
    seen = []

    def llm(messages):
        seen.append(messages)
        return "not json" if len(seen) == 1 else json.dumps(GOOD_PLAN)

    data, attempts = call_with_retry(llm, [{"role": "user", "content": "x"}], validator=check_schema)
    assert attempts == 2
    assert "not valid JSON" in seen[1][-1]["content"]


def test_regenerate_returns_new_plan():
    plan = regenerate_topic(make_llm([json.dumps(NEW_PLAN)]), "Loops", ["Write a loop"], GOOD_PLAN)
    assert plan["title"] == "Loops (fresh)"


def test_regenerate_rejects_same_explanation():
    same = dict(NEW_PLAN, explanation=GOOD_PLAN["explanation"])
    with pytest.raises(ValueError):
        regenerate_topic(make_llm([json.dumps(same)] * 3), "Variables", [], GOOD_PLAN)


def test_spoken_script_keeps_case_underscore():
    assert "case _" in clean_for_speech("case _: print(x)")


def test_spoken_script_has_title_and_fits_limit():
    script = build_spoken_script(GOOD_PLAN)
    assert script.startswith("Today's lesson is Variables in Python.")
    assert check_script_length(script) == []


def test_classroom_script_is_used_only_when_it_is_complete():
    talk = "Today's lesson is Loops. " + "We repeat the same step many times in a day. " * 12
    good = talk + "Example 1. A clock ticks. Example 2. A fan turns. Well done!"
    plain = build_spoken_script(GOOD_PLAN)
    assert build_classroom_script(lambda m: json.dumps({"script": good}), GOOD_PLAN) == good
    for bad in ("not json", "[]", json.dumps({"script": talk}), json.dumps({"script": "Example 1. A. Example 2. B."}),
                json.dumps({"script": good * 9}), json.dumps({"script": None})):
        assert build_classroom_script(lambda m, bad=bad: bad, GOOD_PLAN) == plain

