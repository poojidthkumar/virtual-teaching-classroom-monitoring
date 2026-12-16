"""
M1-G06: Single-topic regeneration.
When the teacher clicks Regenerate on one topic, only that topic is rebuilt.
Uses the M1-G05 retry logic (validation_retry.call_with_retry).
The LLM call is passed in as a function, so tests run without an API key.
"""
from validation_retry import call_with_retry, check_schema

MAX_EXPLANATION_WORDS = 200

SYSTEM_ROLE = (
    "You are an expert diploma-level computer engineering teacher. "
    "Respond ONLY with valid JSON, no extra text."
)


def build_regen_messages(topic, objectives, previous_plan=None):
    previous_text = previous_plan.get("explanation", "") if previous_plan else ""
    user_text = (
        f"Topic: {topic}\n"
        f"Learning objectives: {'; '.join(objectives)}\n"
        "The teacher asked to regenerate this topic. Write a fresh explanation "
        "and different examples from the previous version.\n"
        f"Previous explanation (do not repeat it): {previous_text}\n\n"
        'Return JSON only: {"title": "string", "explanation": "string", "examples": ["string", "string"]}'
    )
    return [
        {"role": "system", "content": SYSTEM_ROLE},
        {"role": "user", "content": user_text},
    ]


def check_plan(data) -> list:
    """Schema check plus lesson rules (2 examples, max 200 words)."""
    errors = check_schema(data)
    if errors:
        return errors
    if len(data["examples"]) != 2:
        errors.append("examples must be exactly 2")
    if len(data["explanation"].split()) > MAX_EXPLANATION_WORDS:
        errors.append(f"explanation is over {MAX_EXPLANATION_WORDS} words")
    return errors


def regenerate_topic(llm_call, topic, objectives, previous_plan=None, max_retries=2) -> dict:
    """Rebuild one topic's lesson plan. Raises ValueError if it fails or repeats the old text."""
    messages = build_regen_messages(topic, objectives, previous_plan)
    data, _attempts = call_with_retry(llm_call, messages, validator=check_plan, max_retries=max_retries)

    if previous_plan and data["explanation"].strip() == previous_plan.get("explanation", "").strip():
        raise ValueError("regenerated explanation is the same as the previous one")
    return data


def replace_topic_plan(lesson_plans: dict, topic: str, new_plan: dict) -> dict:
    """lesson_plans maps topic -> plan. Only the given topic changes; the others stay as they are."""
    updated = dict(lesson_plans)
    updated[topic] = new_plan
    return updated