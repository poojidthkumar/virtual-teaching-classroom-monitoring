"""
M1-G04: Offline tests for activities and mini-quizzes (no API key needed).
Run: python tests/test_activities_quiz.py
"""
import json, os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from activities_quiz import validate_activities_quiz, generate_activities_quiz, generate_lesson_package

GOOD_PLAN = {
    "title": "Variables in Python",
    "explanation": "A variable is a name that stores a value. Python creates a variable when you assign it.",
    "examples": ["A game stores the score in a variable.", "An app stores a student name in a variable."],
}

QUESTION = {"question": "Which word stores a value?", "options": ["Variable", "Loop", "Module", "Comment"], "answer": 0}
GOOD_ACT = {
    "activities": ["Write one variable and print it.", "Store two numbers and add them.", "Change a variable value and print again."],
    "quiz": [QUESTION, dict(QUESTION), dict(QUESTION)],
}


def make_llm(responses):
    it = iter(responses)
    return lambda messages: next(it)


def expect_value_error(func):
    try:
        func()
    except ValueError:
        return True
    return False


def test_good_data_is_valid():
    assert validate_activities_quiz(GOOD_ACT) == []


def test_not_json_raises():
    assert expect_value_error(lambda: generate_activities_quiz(lambda m: "Sure, here you go", "Variables", "text"))


def test_three_options_is_flagged():
    bad = json.loads(json.dumps(GOOD_ACT))
    bad["quiz"][0]["options"] = ["Variable", "Loop", "Module"]
    assert any("4 options" in e for e in validate_activities_quiz(bad))


def test_answer_out_of_range_is_flagged():
    bad = json.loads(json.dumps(GOOD_ACT))
    bad["quiz"][1]["answer"] = 4
    assert any("answer" in e for e in validate_activities_quiz(bad))


def test_wrong_quiz_count_raises():
    bad = dict(GOOD_ACT, quiz=[QUESTION])
    assert expect_value_error(lambda: generate_activities_quiz(lambda m: json.dumps(bad), "Variables", "text"))


def test_package_combines_plan_and_activities():
    llm = make_llm([json.dumps(GOOD_PLAN), json.dumps(GOOD_ACT)])
    pkg = generate_lesson_package(llm, "Python", "Unit 1", "Variables", ["Declare variables"])
    assert pkg["title"] == "Variables in Python"
    assert len(pkg["activities"]) == 3
    assert len(pkg["quiz"]) == 3


if __name__ == "__main__":
    test_good_data_is_valid()
    test_not_json_raises()
    test_three_options_is_flagged()
    test_answer_out_of_range_is_flagged()
    test_wrong_quiz_count_raises()
    test_package_combines_plan_and_activities()
    print("PASS: all activities and quiz tests")