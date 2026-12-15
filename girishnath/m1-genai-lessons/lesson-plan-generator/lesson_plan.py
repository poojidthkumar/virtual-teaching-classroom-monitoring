"""
M1-G03: GenAI lesson-plan generator.
Builds a lesson plan (explanation + 2 real-world examples) for one topic.
The LLM call is passed in as a function, so tests run without an API key.
"""
import json

SYSTEM_ROLE = (
    "You are an expert diploma-level computer engineering teacher. "
    "Respond ONLY with valid JSON, no extra text."
)

LESSON_PLAN_TEMPLATE = """
Course: {course_name}
Unit: {unit_title}
Topic: {topic}
Learning objectives: {objectives}

Task: Write a lesson plan for this topic.
Rules:
- explanation: clear, simple English, maximum 200 words.
- examples: exactly 2 real-world examples, each 1 to 2 sentences.
- Stay within this topic only.

Return JSON in exactly this shape:
{{"title": "string", "explanation": "string", "examples": ["string", "string"]}}
"""

MAX_EXPLANATION_WORDS = 200


def build_messages(course_name, unit_title, topic, objectives):
    user_text = LESSON_PLAN_TEMPLATE.format(
        course_name=course_name,
        unit_title=unit_title,
        topic=topic,
        objectives="; ".join(objectives),
    )
    return [
        {"role": "system", "content": SYSTEM_ROLE},
        {"role": "user", "content": user_text},
    ]


def validate_plan(plan: dict) -> list:
    """Return a list of problems. Empty list means the plan is valid."""
    errors = []
    for key in ("title", "explanation", "examples"):
        if key not in plan:
            errors.append(f"missing '{key}'")
    if errors:
        return errors

    if not isinstance(plan["title"], str) or not plan["title"].strip():
        errors.append("title is empty")

    if not isinstance(plan["explanation"], str) or not plan["explanation"].strip():
        errors.append("explanation is empty")
    elif len(plan["explanation"].split()) > MAX_EXPLANATION_WORDS:
        errors.append(f"explanation is over {MAX_EXPLANATION_WORDS} words")

    examples = plan["examples"]
    if not isinstance(examples, list) or len(examples) != 2:
        errors.append("examples must be a list of exactly 2 items")

    return errors


def generate_plan(llm_call, course_name, unit_title, topic, objectives) -> dict:
    """
    llm_call(messages) -> str: sends the messages to the LLM and returns its raw text.
    Returns a validated lesson plan dict, or raises ValueError.
    """
    messages = build_messages(course_name, unit_title, topic, objectives)
    raw = llm_call(messages)

    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError("LLM output is not valid JSON")

    errors = validate_plan(plan)
    if errors:
        raise ValueError("lesson plan invalid: " + "; ".join(errors))
    return plan