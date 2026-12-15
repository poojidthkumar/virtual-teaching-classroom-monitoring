"""
M1-G05: Offline tests for JSON validation and retry (no API key needed).
Run: python tests/test_validation_retry.py
"""
import json, os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from validation_retry import check_schema, call_with_retry

GOOD = {"title": "Loops", "explanation": "A loop repeats code.", "examples": ["Shopping list", "Counting steps"]}
USER_MSG = [{"role": "user", "content": "Make a lesson plan."}]


def make_llm(responses, seen):
    it = iter(responses)

    def llm(messages):
        seen.append(messages)
        return next(it)

    return llm


def test_valid_on_first_try():
    seen = []
    data, attempts = call_with_retry(make_llm([json.dumps(GOOD)], seen), USER_MSG)
    assert attempts == 1
    assert data["title"] == "Loops"


def test_retry_after_bad_json():
    seen = []
    data, attempts = call_with_retry(make_llm(["Sure, here it is", json.dumps(GOOD)], seen), USER_MSG)
    assert attempts == 2
    assert "not valid JSON" in seen[1][-1]["content"]


def test_retry_after_missing_key():
    seen = []
    bad = {"title": "Loops"}
    data, attempts = call_with_retry(make_llm([json.dumps(bad), json.dumps(GOOD)], seen), USER_MSG)
    assert attempts == 2
    assert "missing 'explanation'" in seen[1][-1]["content"]


def test_gives_up_after_max_retries():
    seen = []
    failed = False
    try:
        call_with_retry(make_llm(["bad", "bad", "bad"], seen), USER_MSG, max_retries=2)
    except ValueError:
        failed = True
    assert failed
    assert len(seen) == 3


def test_schema_flags_wrong_type():
    errors = check_schema({"title": 1, "explanation": "x", "examples": []})
    assert "'title' must be str" in errors


def test_schema_accepts_good_data():
    assert check_schema(GOOD) == []


if __name__ == "__main__":
    test_valid_on_first_try()
    test_retry_after_bad_json()
    test_retry_after_missing_key()
    test_gives_up_after_max_retries()
    test_schema_flags_wrong_type()
    test_schema_accepts_good_data()
    print("PASS: all validation and retry tests")