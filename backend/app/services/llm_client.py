"""
LLM client for the lesson services.
URL, key and model come from app.core.config (.env in repository root).
"""
import logging
import re
import time

import requests

from app.core.config import get_settings


logger = logging.getLogger("app.llm")


def extract_json_text(raw: str) -> str:
    """Remove ```json fences and any text before or after the JSON object."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return text[start:end + 1]
    return text


class LLMAuthError(RuntimeError):
    """The LLM rejected the API key: every further call would fail too."""


class LLMBusyError(RuntimeError):
    """Every model has reached its limit. wait = seconds until the first one is free again."""

    def __init__(self, wait: float, status: int = 429):
        self.wait = max(1.0, wait)
        super().__init__(f"LLM error {status}: the AI limit is reached. It is free again in about {minutes(self.wait)}")


def minutes(seconds: float) -> str:
    whole = max(1, round(seconds / 60))
    return f"{whole} minute" + ("" if whole == 1 else "s")


# Free LLM plans limit requests and tokens per minute and per day, for each model.
# On HTTP 429 (or a temporary 5xx) that model rests as long as the server asks
# (Retry-After) and the next model is used. When all of them rest, a short time is
# waited here; a longer one is reported as LLMBusyError, so the caller can continue later.
RETRY_STATUSES = (429, 500, 502, 503)
NOT_THIS_MODEL = (400, 404, 413)         # retired, or the text is too long for it
MAX_RETRIES = 4
MAX_WAIT_SECONDS = 30.0
MODEL_PROBLEM_SECONDS = 3600.0

_rest_until: dict[str, float] = {}       # model -> time.monotonic() when it may be used again


def forget_limits() -> None:
    _rest_until.clear()


def _retry_wait(response, attempt: int) -> float:
    try:
        wait = float(response.headers.get("Retry-After", ""))
    except ValueError:
        wait = 2.0 * (2 ** attempt)      # 2, 4, 8, 16 seconds
    return max(wait, 1.0)


def _models(settings) -> list[str]:
    names = [settings.llm_model, *settings.llm_fallback_models.split(",")]
    return list(dict.fromkeys(name.strip() for name in names if name.strip()))


def _ask(settings, model: str, messages: list[dict], max_tokens: int):
    body = {"model": model, "messages": messages, "temperature": 0.4, "max_tokens": max_tokens}
    if "gpt-oss" in model or "qwen3.8" in model:
        body["reasoning_effort"] = "low"        # hidden thinking counts against the limit
    return requests.post(settings.llm_url, headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                         json=body, timeout=90)


def call_llm(messages: list[dict], sleep=time.sleep, max_tokens: int = 3500) -> str:
    settings = get_settings()
    if not settings.llm_api_key:
        raise LLMAuthError("LLM_API_KEY is not set in .env")
    models = _models(settings)
    pauses, status, tries = 0, 429, 0
    while True:
        now = time.monotonic()
        model = next((m for m in models if _rest_until.get(m, 0) <= now), None)
        if model is None:
            model = min(models, key=lambda m: _rest_until[m])
            wait = _rest_until[model] - now
            if wait > MAX_WAIT_SECONDS or pauses >= MAX_RETRIES:
                raise LLMBusyError(wait, status)
            sleep(round(wait, 1))
            pauses += 1
        response = _ask(settings, model, messages, max_tokens)
        status = response.status_code
        if status == 200:
            _rest_until.pop(model, None)
            return extract_json_text(response.json()["choices"][0]["message"]["content"] or "")
        if status in (401, 403):
            raise LLMAuthError(
                f"LLM error {status}: the API key was rejected. Check LLM_API_KEY in .env and restart the server"
            )
        if status in RETRY_STATUSES:
            _rest_until[model] = time.monotonic() + _retry_wait(response, pauses)
        elif status in NOT_THIS_MODEL and len(models) > 1 and tries < len(models):
            logger.warning("Model %s cannot be used (LLM error %s), trying the next one", model, status)
            _rest_until[model] = time.monotonic() + MODEL_PROBLEM_SECONDS
            tries += 1
        else:
            raise RuntimeError(f"LLM error {status}")
