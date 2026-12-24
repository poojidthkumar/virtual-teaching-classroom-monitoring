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
    monkeypatch.setattr(get_settings(), "llm_fallback_models", "")


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(llm_client.time, "monotonic", lambda: now[0])
    yield now
    llm_client.forget_limits()


@pytest.fixture
def passing(clock):
    """A sleep that only moves the clock and notes the time."""
    def make(waits):
        def sleep(seconds):
            waits.append(seconds)
            clock[0] += seconds
        return sleep
    return make


def test_retries_after_429_then_succeeds(monkeypatch, key, passing):
    replies = [FakeResponse(429, {"Retry-After": "3"}), FakeResponse(429), FakeResponse(200)]
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: replies.pop(0))
    waits = []
    assert llm_client.call_llm([{"role": "user", "content": "x"}], sleep=passing(waits)) == '{"a": 1}'
    assert waits == [3.0, 4.0]          # Retry-After header, then 2 * 2**1


def test_gives_up_after_max_retries(monkeypatch, key, passing):
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: FakeResponse(429))
    waits = []
    with pytest.raises(RuntimeError, match="LLM error 429"):
        llm_client.call_llm([{"role": "user", "content": "x"}], sleep=passing(waits))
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


def test_next_model_is_used_when_one_reaches_its_limit(monkeypatch, key, clock):
    monkeypatch.setattr(get_settings(), "llm_fallback_models", "second, third")
    limits = {get_settings().llm_model: "900", "second": "600"}
    asked = []

    def post(url, json, **_):
        asked.append(json["model"])
        return FakeResponse(429, {"Retry-After": limits[json["model"]]}) if json["model"] in limits else FakeResponse(200)
    monkeypatch.setattr(llm_client.requests, "post", post)
    never = lambda s: pytest.fail("must not wait")
    llm_client.call_llm([], sleep=never)
    llm_client.call_llm([], sleep=never)
    assert asked == [get_settings().llm_model, "second", "third", "third"]      # resting models are not asked
    limits["third"] = "1200"
    with pytest.raises(llm_client.LLMBusyError, match="free again in about 10 minutes") as busy:
        llm_client.call_llm([], sleep=never)
    assert busy.value.wait == 600
    clock[0] += 600
    del limits["second"]
    llm_client.call_llm([], sleep=never)
    assert asked[-1] == "second"


def test_a_retired_model_is_skipped(monkeypatch, key):
    monkeypatch.setattr(get_settings(), "llm_fallback_models", "second")
    monkeypatch.setattr(llm_client.requests, "post",
                        lambda url, json, **_: FakeResponse(200 if json["model"] == "second" else 404))
    assert llm_client.call_llm([], sleep=lambda s: None)
    monkeypatch.setattr(llm_client.requests, "post", lambda *a, **k: FakeResponse(400))
    llm_client.forget_limits()
    with pytest.raises(RuntimeError, match="LLM error 4"):
        llm_client.call_llm([], sleep=lambda s: None)
