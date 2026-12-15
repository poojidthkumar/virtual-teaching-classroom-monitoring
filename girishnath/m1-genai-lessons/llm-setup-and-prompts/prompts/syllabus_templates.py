"""
M1-G02: Prompt templates to extract units, topics and learning objectives.
"""
import json

REQUIRED_KEYS = {"unit_no", "unit_title", "topics", "learning_objectives"}

FEW_SHOT_EXAMPLE = {
    "units": [
        {
            "unit_no": 1,
            "unit_title": "Introduction to Python",
            "topics": ["variables", "data types"],
            "learning_objectives": [
                "Declare variables and use basic data types."
            ],
        }
    ]
}

UNIT_EXTRACTION_TEMPLATE = """
Syllabus text:
\"\"\"
{syllabus_text}
\"\"\"

Task: Extract every unit with its topics and learning objectives.
Rules:
- Keep unit numbers and titles exactly as written in the syllabus.
- Each topic is 1 to 5 words.
- Each unit has 1 to 6 learning objectives, each starting with a verb.
- Do not invent units that are not in the syllabus.

Example output (format only, not content):
{example}

Return JSON only, in exactly this shape:
{{"units": [{{"unit_no": 1, "unit_title": "string", "topics": ["string"], "learning_objectives": ["string"]}}]}}
"""


def build_unit_prompt(syllabus_text: str) -> str:
    return UNIT_EXTRACTION_TEMPLATE.format(
        syllabus_text=syllabus_text,
        example=json.dumps(FEW_SHOT_EXAMPLE, indent=2),
    )


def validate_units(data: dict) -> list:
    """Return a list of problems. Empty list means the output is valid."""
    errors = []
    units = data.get("units")
    if not isinstance(units, list) or not units:
        return ["'units' must be a non-empty list"]
    for i, u in enumerate(units, 1):
        missing = REQUIRED_KEYS - set(u)
        if missing:
            errors.append(f"unit {i}: missing {sorted(missing)}")
            continue
        if not isinstance(u["unit_no"], int):
            errors.append(f"unit {i}: unit_no must be int")
        if not u["topics"]:
            errors.append(f"unit {i}: no topics")
        if not 1 <= len(u["learning_objectives"]) <= 6:
            errors.append(f"unit {i}: learning_objectives count must be 1-6")
    return errors