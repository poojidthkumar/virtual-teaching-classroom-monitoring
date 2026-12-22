"""LLM client retry on rate limits (HTTP 429)."""
import pytest

from app.core.config import get_settings
from app.services import llm_client


class FakeResponse:
    def __init__(self, status, headers=None, content='{"a": 1}'):
        self.status_code = status
        self.headers = headers or {}
        self._content = content

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_api_key", "test-key")


def test_retries_after_429_then_succeeds(monkeypatch, key):
    replies = [FakeResponse(429, {"Retry-After": "3"}), FakeResponse(429), FakeResponse(200)]
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: replies.pop(0))
    waits = []
    assert llm_client.call_llm([{"role": "user", "content": "x"}], sleep=waits.append) == '{"a": 1}'
    assert waits == [3.0, 4.0]          # Retry-After header, then 2 * 2**1


def test_gives_up_after_max_retries(monkeypatch, key):
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: FakeResponse(429))
    waits = []
    with pytest.raises(RuntimeError, match="LLM error 429"):
        llm_client.call_llm([{"role": "user", "content": "x"}], sleep=waits.append)
    assert len(waits) == llm_client.MAX_RETRIES and max(waits) <= llm_client.MAX_WAIT_SECONDS


def test_other_errors_are_not_retried(monkeypatch, key):
    calls = []
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: calls.append(1) or FakeResponse(401))
    with pytest.raises(RuntimeError, match="LLM error 401"):  # LLMAuthError is a RuntimeError
        llm_client.call_llm([{"role": "user", "content": "x"}], sleep=lambda s: None)
    assert len(calls) == 1


def test_rejected_key_gives_a_clear_error(monkeypatch, key):
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: FakeResponse(401))
    with pytest.raises(llm_client.LLMAuthError, match="Check LLM_API_KEY in .env"):
        llm_client.call_llm([{"role": "user", "content": "x"}], sleep=lambda s: None)
