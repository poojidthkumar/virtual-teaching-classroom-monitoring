"""
M1-G03: Offline tests for the lesson-plan generator (no API key needed).
Run: python tests/test_lesson_plan.py
"""
import json, os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from lesson_plan import build_messages, validate_plan, generate_plan

GOOD_PLAN = {
    "title": "Variables in Python",
    "explanation": "A variable is a name that stores a value. Python creates a variable when you assign it.",
    "examples": [
        "A game stores the player's score in a variable.",
        "A school app stores a student's name in a variable.",
    ],
}


def fake_llm_good(messages):
    return json.dumps(GOOD_PLAN)


def fake_llm_not_json(messages):
    return "Sure! Here is your lesson plan."


def fake_llm_one_example(messages):
    return json.dumps(dict(GOOD_PLAN, examples=["Only one example."]))


def fake_llm_long_explanation(messages):
    return json.dumps(dict(GOOD_PLAN, explanation="word " * 250))


def expect_value_error(func):
    try:
        func()
    except ValueError:
        return True
    return False


def test_messages_contain_topic_and_objectives():
    msgs = build_messages("Python", "Unit 1", "Variables", ["Declare variables"])
    assert msgs[0]["role"] == "system"
    assert "Topic: Variables" in msgs[1]["content"]
    assert "Declare variables" in msgs[1]["content"]


def test_good_plan_is_valid():
    assert validate_plan(GOOD_PLAN) == []


def test_generate_returns_plan():
    plan = generate_plan(fake_llm_good, "Python", "Unit 1", "Variables", ["Declare variables"])
    assert plan["title"] == "Variables in Python"
    assert len(plan["examples"]) == 2


def test_not_json_raises():
    assert expect_value_error(
        lambda: generate_plan(fake_llm_not_json, "Python", "Unit 1", "Variables", [])
    )


def test_wrong_example_count_raises():
    assert expect_value_error(
        lambda: generate_plan(fake_llm_one_example, "Python", "Unit 1", "Variables", [])
    )


def test_long_explanation_raises():
    assert expect_value_error(
        lambda: generate_plan(fake_llm_long_explanation, "Python", "Unit 1", "Variables", [])
    )


if __name__ == "__main__":
    test_messages_contain_topic_and_objectives()
    test_good_plan_is_valid()
    test_generate_returns_plan()
    test_not_json_raises()
    test_wrong_example_count_raises()
    test_long_explanation_raises()
    print("PASS: all lesson-plan tests")