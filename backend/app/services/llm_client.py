"""
LLM client for the lesson services.
URL, key and model come from app.core.config (.env in repository root).
"""
import re

import requests

from app.core.config import get_settings


def extract_json_text(raw: str) -> str:
    """Remove ```json fences and any text before or after the JSON object."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return text[start:end + 1]
    return text


def call_llm(messages: list[dict]) -> str:
    settings = get_settings()
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not set in .env")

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
    if response.status_code != 200:
        raise RuntimeError(f"LLM error {response.status_code}")

    raw = response.json()["choices"][0]["message"]["content"]
    return extract_json_text(raw)