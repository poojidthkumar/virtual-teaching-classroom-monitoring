"""
M1-G02: Offline tests for the syllabus prompt templates (no API key needed).
Run: python tests/test_templates.py
"""
import os, sys

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "prompts"))
from syllabus_templates import build_unit_prompt, validate_units, FEW_SHOT_EXAMPLE


def test_prompt_contains_syllabus():
    p = build_unit_prompt("Unit 1: Python basics")
    assert "Unit 1: Python basics" in p
    assert "Return JSON only" in p


def test_example_is_valid():
    assert validate_units(FEW_SHOT_EXAMPLE) == []


def test_validator_catches_missing_keys():
    assert validate_units({"units": [{"unit_no": 1}]})


if __name__ == "__main__":
    test_prompt_contains_syllabus()
    test_example_is_valid()
    test_validator_catches_missing_keys()
    print("PASS: all template tests")