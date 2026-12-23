"""Teacher voice: boy and girl voices in three languages, word times, stored audio. No online calls."""
import base64
import sys
from types import SimpleNamespace

import pytest

from app.api.student_learning import get_speech_service, get_translation_llm
from app.main import app
from app.services.speech import VOICES, SpeechUnavailable, speak, speakable, synthesize, word_marks
from tests.conftest import auth_header
from tests.test_translation import FakeLLM, get, lesson  # noqa: F401  (fixture)


class FakeSpeech:
    def __init__(self):
        self.calls = []

    def __call__(self, text, voice):
        self.calls.append((voice, text))
        return b"ID3" + voice.encode(), [(i * 300, w) for i, w in enumerate(text.split())]


@pytest.fixture
def service():
    fake = FakeSpeech()
    app.dependency_overrides[get_speech_service] = lambda: fake
    app.dependency_overrides[get_translation_llm] = lambda: FakeLLM()
    yield fake
    app.dependency_overrides.pop(get_speech_service, None)
    app.dependency_overrides.pop(get_translation_llm, None)


def ask(client, tokens, lesson_id, index, role="student", **params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return client.get(f"/api/student/lessons/{lesson_id}/speech/{index}?{query}", headers=auth_header(tokens[role]))


def test_every_language_has_a_boy_and_a_girl_voice():
    assert set(VOICES) == {"en", "ta", "te"}
    names = [v for pair in VOICES.values() for v in (pair["male"], pair["female"])]
    assert len(set(names)) == 6


def test_word_marks_skip_words_read_differently():
    assert word_marks("The CPU runs 2 apps", [(0, "The"), (200, "CPU"), (500, "runs"), (700, "two"), (900, "apps")]) == [
        [0, 0], [200, 4], [500, 8], [900, 15]]


def test_speech_uses_the_chosen_voice_and_is_stored(client, tokens, lesson, service):  # noqa: F811
    body = ask(client, tokens, lesson[0], 4, voice="female").json()
    assert base64.b64decode(body["audio"]) == b"ID3en-IN-NeerjaNeural"
    assert body["marks"][:2] == [[0, 0], [300, 3]]               # "It needs memory."
    calls = len(service.calls)
    assert ask(client, tokens, lesson[0], 4, voice="female").json() == body and len(service.calls) == calls
    assert ask(client, tokens, lesson[0], 4, voice="male").status_code == 200
    assert service.calls[-1][0] == "en-IN-PrabhatNeural"


def test_translated_speech_needs_the_translation_first(client, tokens, lesson, service):  # noqa: F811
    assert ask(client, tokens, lesson[0], 0, language="ta").status_code == 404
    text = get(client, tokens, lesson[0]).json()["sentences"][0]["text"]
    assert ask(client, tokens, lesson[0], 0, language="ta", voice="male").status_code == 200
    assert service.calls[-1] == ("ta-IN-ValluvarNeural", text)


def test_speech_is_only_for_approved_lessons(client, tokens, lesson, service):  # noqa: F811
    assert ask(client, tokens, lesson[1], 0).status_code == 404
    assert ask(client, tokens, lesson[0], 99).status_code == 404
    assert ask(client, tokens, lesson[0], 0, voice="robot").status_code == 422
    assert ask(client, tokens, lesson[0], 0, role="teacher").status_code == 403
    assert service.calls == []


def test_service_switched_off(client, tokens, lesson):  # noqa: F811
    r = ask(client, tokens, lesson[0], 1)
    assert r.status_code == 503 and "switched off" in r.json()["detail"]


def test_failed_speech_is_not_stored():
    def broken(text, voice):
        raise SpeechUnavailable("no answer")
    with pytest.raises(SpeechUnavailable):
        speak("Never stored", "en", "male", broken)
    assert speak("Never stored", "en", "male", FakeSpeech())[1] == [[0, 0], [300, 6]]


def test_missing_package_has_a_clear_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "edge_tts", None)           # as if pip install was not run
    monkeypatch.setattr("app.services.speech.get_settings", lambda: SimpleNamespace(tts_enabled=True))
    with pytest.raises(SpeechUnavailable, match="not installed"):
        synthesize("Hello.", "en-IN-PrabhatNeural")


def test_no_english_word_is_joined_to_an_indian_ending():
    """The Tamil and Telugu voices say only the ending of "languages-ல"."""
    assert speakable("மற்ற languages-ல loops, user\u2011க்கு அது.") == "மற்ற languages ல loops, user கு அது."
    assert speakable('Python-ன் "Fruits"-னு எழுது.') == "Python ஓட Fruits னு எழுது."
    assert speakable("ఇది paradigmsకి support.") == "ఇది paradigms కి support."


def test_code_symbols_are_spoken():
    assert speakable("A comment starts with (#) here.") == "A comment starts with, hash, here."
    assert speakable("Operators (+, -, *, -) work: total = unit_price * 2.") == "Operators, plus, minus, star, minus, work: total equals unit price times 2."
    assert speakable("The __init__ method and case _ (default).") == "The init method and case underscore, default."
    assert speakable("Use *args and **kwargs, x >= 5.") == "Use star args and double star kwargs, x greater than or equal to 5."
    assert speakable("20% off for well-known f-strings.") == "20% off for well-known f-strings."


def test_marks_stay_in_place_around_symbols():
    text = "Use # for a comment, ways a hash"
    said = [(i, w) for i, w in enumerate("Use hash for a comment, ways a hash".split())]
    assert word_marks(text, said) == [[0, 0], [2, 6], [3, 10], [4, 12], [5, 21], [6, 26], [7, 28]]


def test_a_dropped_connection_is_tried_again(monkeypatch):
    calls = []

    async def stream(text, voice):
        calls.append(text)
        if len(calls) == 1:
            raise ConnectionError("closed")
        return b"sound", [(0, "Hi")]
    monkeypatch.setattr("app.services.speech._stream", stream)
    monkeypatch.setattr("app.services.speech.get_settings", lambda: SimpleNamespace(tts_enabled=True))
    assert synthesize("Hi", "en-IN-PrabhatNeural")[0] == b"sound" and len(calls) == 2
