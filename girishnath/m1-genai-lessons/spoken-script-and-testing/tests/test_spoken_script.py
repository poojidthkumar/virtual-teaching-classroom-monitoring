"""
M1-G07: Offline tests for spoken-ready scripts (no API key needed).
Run: python tests/test_spoken_script.py
"""
import os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from spoken_script import (
    LLM_OPTIONS, MAX_SCRIPT_WORDS, MAX_TOKENS,
    build_spoken_script, check_script_length, clean_for_speech, estimate_tokens, trim_to_limit,
)

PLAN = {
    "title": "Variables in Python",
    "explanation": "A **variable** stores a value. Python creates it when you assign it.",
    "examples": ["A game stores the score in a variable.", "An app stores a student name."],
}


def test_markdown_and_bullets_removed():
    text = "## Heading\n- first point\n* **bold** text -> next step"
    cleaned = clean_for_speech(text)
    for symbol in ["#", "*", "->", "- "]:
        assert symbol not in cleaned, symbol
    assert "then" in cleaned


def test_script_has_title_and_examples():
    script = build_spoken_script(PLAN)
    assert script.startswith("Today's lesson is Variables in Python.")
    assert "Example 1." in script and "Example 2." in script
    assert "**" not in script


def test_short_script_passes_length_check():
    assert check_script_length(build_spoken_script(PLAN)) == []


def test_long_script_fails_length_check():
    assert check_script_length("word " * (MAX_SCRIPT_WORDS + 5))


def test_trim_ends_at_sentence():
    long_text = "This is a sentence. " * 500
    trimmed = trim_to_limit(long_text)
    assert len(trimmed.split()) <= MAX_SCRIPT_WORDS
    assert trimmed.endswith(".")


def test_token_settings_match_budget():
    assert LLM_OPTIONS["max_tokens"] == MAX_TOKENS
    assert estimate_tokens("one two three") == int(3 * 1.4)


if __name__ == "__main__":
    test_markdown_and_bullets_removed()
    test_script_has_title_and_examples()
    test_short_script_passes_length_check()
    test_long_script_fails_length_check()
    test_trim_ends_at_sentence()
    test_token_settings_match_budget()
    print("PASS: all spoken script tests")