"""
JSON schema validation and retry (from M1-G05).
If the LLM returns invalid JSON or breaks the schema, the errors are sent back
to the model and it is asked again, up to max_retries times.
"""
import json

LESSON_SCHEMA = {
    "title": str,
    "explanation": str,
    "examples": list,
}


def check_schema(data, schema=LESSON_SCHEMA) -> list:
    """Return a list of problems. Empty list means the schema matches."""
    if not isinstance(data, dict):
        return ["response is not a JSON object"]
    errors = []
    for key, expected_type in schema.items():
        if key not in data:
            errors.append(f"missing '{key}'")
        elif not isinstance(data[key], expected_type):
            errors.append(f"'{key}' must be {expected_type.__name__}")
    return errors


def call_with_retry(llm_call, messages, validator=check_schema, max_retries=2):
    """Returns (data, attempts). Raises ValueError if every attempt fails."""
    history = list(messages)
    last_errors = []

    for attempt in range(1, max_retries + 2):
        raw = llm_call(history)
        try:
            data = json.loads(raw)
            errors = validator(data)
        except json.JSONDecodeError:
            errors = ["response is not valid JSON"]

        if not errors:
            return data, attempt

        last_errors = errors
        history = history + [
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": "Your answer was invalid: " + "; ".join(errors)
                + ". Return ONLY corrected valid JSON, no extra text.",
            },
        ]

    raise ValueError(f"failed after {max_retries + 1} attempts: " + "; ".join(last_errors))