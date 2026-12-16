"""
M1-G06: Offline tests for single-topic regeneration (no API key needed).
Run: python tests/test_regenerate.py
"""
import json, os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from regenerate import build_regen_messages, regenerate_topic, replace_topic_plan

OLD_PLAN = {
    "title": "Loops",
    "explanation": "A loop repeats a block of code.",
    "examples": ["Counting steps", "Reading a list"],
}
NEW_PLAN = {
    "title": "Loops (fresh)",
    "explanation": "A loop runs the same instructions again until a condition changes.",
    "examples": ["Playing a song on repeat", "Checking every item in a shopping cart"],
}


def make_llm(responses, seen):
    it = iter(responses)

    def llm(messages):
        seen.append(messages)
        return next(it)

    return llm


def expect_value_error(func):
    try:
        func()
    except ValueError:
        return True
    return False


def test_prompt_contains_previous_text_and_regenerate_hint():
    msgs = build_regen_messages("Loops", ["Write a for loop"], OLD_PLAN)
    assert "A loop repeats a block of code." in msgs[1]["content"]
    assert "regenerate" in msgs[1]["content"].lower()


def test_returns_new_plan():
    seen = []
    plan = regenerate_topic(make_llm([json.dumps(NEW_PLAN)], seen), "Loops", ["Write a for loop"], OLD_PLAN)
    assert plan["title"] == "Loops (fresh)"


def test_retries_bad_json_then_succeeds():
    seen = []
    plan = regenerate_topic(make_llm(["not json", json.dumps(NEW_PLAN)], seen), "Loops", [], OLD_PLAN)
    assert plan["title"] == "Loops (fresh)"
    assert len(seen) == 2


def test_same_explanation_raises():
    same = dict(NEW_PLAN, explanation=OLD_PLAN["explanation"])
    seen = []
    assert expect_value_error(
        lambda: regenerate_topic(make_llm([json.dumps(same)], seen), "Loops", [], OLD_PLAN)
    )


def test_wrong_example_count_raises():
    bad = dict(NEW_PLAN, examples=["only one"])
    seen = []
    assert expect_value_error(
        lambda: regenerate_topic(make_llm([json.dumps(bad)] * 3, seen), "Loops", [], OLD_PLAN, max_retries=2)
    )


def test_only_one_topic_changes():
    plans = {"Loops": OLD_PLAN, "Functions": {"title": "Functions", "explanation": "x", "examples": ["a", "b"]}}
    updated = replace_topic_plan(plans, "Loops", NEW_PLAN)
    assert updated["Loops"]["title"] == "Loops (fresh)"
    assert updated["Functions"] == plans["Functions"]
    assert plans["Loops"] == OLD_PLAN  # original dict not modified


if __name__ == "__main__":
    test_prompt_contains_previous_text_and_regenerate_hint()
    test_returns_new_plan()
    test_retries_bad_json_then_succeeds()
    test_same_explanation_raises()
    test_wrong_example_count_raises()
    test_only_one_topic_changes()
    print("PASS: all regeneration tests")