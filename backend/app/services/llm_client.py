"""
LLM client for the lesson services.
URL, key and model come from app.core.config (.env in repository root).
"""
import re
import time

import requests

from app.core.config import get_settings


def extract_json_text(raw: str) -> str:
    """Remove ```json fences and any text before or after the JSON object."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return text[start:end + 1]
    return text


class LLMAuthError(RuntimeError):
    """The LLM rejected the API key: every further call would fail too."""


# Free LLM plans limit requests per minute. On HTTP 429 (or a temporary 5xx)
# wait as the server asks (Retry-After) and try again, a few times.
RETRY_STATUSES = (429, 500, 502, 503)
MAX_RETRIES = 4
MAX_WAIT_SECONDS = 30.0


def _retry_wait(response, attempt: int) -> float:
    try:
        wait = float(response.headers.get("Retry-After", ""))
    except ValueError:
        wait = 2.0 * (2 ** attempt)      # 2, 4, 8, 16 seconds
    return min(max(wait, 1.0), MAX_WAIT_SECONDS)


def call_llm(messages: list[dict], sleep=time.sleep) -> str:
    settings = get_settings()
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not set in .env")

    for attempt in range(MAX_RETRIES + 1):
        response = requests.post(
            settings.llm_url,
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={
                "model": settings.llm_model,
                "messages": messages,
                "temperature": 0.4,
                "max_tokens": 1200,
            },
            timeout=90,
        )
        if response.status_code in RETRY_STATUSES and attempt < MAX_RETRIES:
            sleep(_retry_wait(response, attempt))
            continue
        break
    if response.status_code in (401, 403):
        raise LLMAuthError(
            f"LLM error {response.status_code}: the API key was rejected. Check LLM_API_KEY in .env and restart the server"
        )
    if response.status_code != 200:
        raise RuntimeError(f"LLM error {response.status_code}")

    raw = response.json()["choices"][0]["message"]["content"]
    return extract_json_text(raw)