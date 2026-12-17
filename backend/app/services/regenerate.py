"""
Single-topic regeneration (from M1-G06).
Only the given topic is rebuilt. Uses the retry logic from validation_retry.
"""
from app.services.validation_retry import call_with_retry, check_schema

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
    errors = check_schema(data)
    if errors:
        return errors
    if len(data["examples"]) != 2:
        errors.append("examples must be exactly 2")
    if len(data["explanation"].split()) > MAX_EXPLANATION_WORDS:
        errors.append(f"explanation is over {MAX_EXPLANATION_WORDS} words")
    return errors


def regenerate_topic(llm_call, topic, objectives, previous_plan=None, max_retries=2) -> dict:
    """Rebuild one topic. Raises ValueError if it fails or repeats the old explanation."""
    messages = build_regen_messages(topic, objectives, previous_plan)
    data, _attempts = call_with_retry(llm_call, messages, validator=check_plan, max_retries=max_retries)

    if previous_plan and data["explanation"].strip() == previous_plan.get("explanation", "").strip():
        raise ValueError("regenerated explanation is the same as the previous one")
    return data


def replace_topic_plan(lesson_plans: dict, topic: str, new_plan: dict) -> dict:
    updated = dict(lesson_plans)
    updated[topic] = new_plan
    return updated