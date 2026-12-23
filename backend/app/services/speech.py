"""Voice of the virtual teacher: text to MP3 with the time of every word.

Uses the edge-tts library, which reaches Microsoft's online speech service
without a key. It is not an official Microsoft API, so it can stop working or
be slow: every sentence is stored after the first use, and the browser has its
own voice as a fallback. Set TTS_ENABLED=false in .env to switch it off.

Check it on a computer, from the backend folder:  python -m app.services.speech
"""
import asyncio
import hashlib
import json
import logging
import os
import re
import tempfile
import threading
from difflib import SequenceMatcher
from pathlib import Path

from app.core.config import get_settings

logger = logging.getLogger("app.speech")

VOICES = {
    "en": {"male": "en-IN-PrabhatNeural", "female": "en-IN-NeerjaNeural"},
    "ta": {"male": "ta-IN-ValluvarNeural", "female": "ta-IN-PallaviNeural"},
    "te": {"male": "te-IN-MohanNeural", "female": "te-IN-ShrutiNeural"},
}
RATE = "-6%"                 # a calm classroom speed
TICKS_PER_MS = 10_000        # the service counts in 100-nanosecond steps
TIMEOUT_SECONDS = 9
ATTEMPTS = 2                 # the service sometimes closes a connection; the next one works

INDIAN = "\u0b80-\u0bff\u0c00-\u0c7f"      # Tamil and Telugu letters
SYMBOLS = [                  # longest first
    (r"\\n", "backslash n"), (">=", "greater than or equal to"), ("<=", "less than or equal to"), ("==", "double equals"),
    ("!=", "not equal to"), (r"\+=", "plus equals"), ("-=", "minus equals"), (r"\*\*", "double star"), ("//", "double slash"),
    ("#", "hash"), (r"\*", "star"), (">", "greater than"), ("<", "less than"), ("=", "equals"), (r"\+", "plus"),
    (r"(?<!\d)%", "percent"), (r"(?<=[\s(])-(?=[\s,)])", "minus"), (r"(?<=\s)/(?=[\s,])", "slash"), (r"\\", "backslash"),
]
# Tamil endings that cannot be said alone -> how they are said after an English word
TAMIL_ENDINGS = {"ன்": "ஓட", "இன்": "ஓட", "ல்": "ல", "இல்": "ல", "க்கு": "கு", "க்கும்": "கும்"}


class SpeechUnavailable(RuntimeError):
    """The speech service is switched off or did not answer."""


async def _stream(text: str, voice: str) -> tuple[bytes, list[tuple[int, str]]]:
    import edge_tts

    audio, words = bytearray(), []
    speech = edge_tts.Communicate(text, voice, rate=RATE, boundary="WordBoundary")
    async for chunk in speech.stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
        elif chunk["type"] == "WordBoundary":
            words.append((int(chunk["offset"] / TICKS_PER_MS), chunk["text"]))
    return bytes(audio), words


def speakable(text: str) -> str:
    """The sentence as the voice must get it, so that no word is left out.

    The Tamil and Telugu voices skip an English word that is joined to an Indian
    ending ("Python-ல", "blocksని"): they say only the ending. With a space
    between them both parts are spoken. Code symbols are written as words.
    """
    text = re.sub("[\u2010\u2011]", "-", text)
    text = re.sub(r"(?<=[\w)\]])\s+\*\s+(?=\w)", " times ", text)          # price * 2, but not "+, -, *"
    for symbol, word in SYMBOLS:
        text = re.sub(symbol, f" {word} ", text)
    text = re.sub(r"(?<=\w)_+|_+(?=\w)", " ", text)                       # total_price, __init__
    text = re.sub(r"_+", " underscore ", text)
    text = re.sub(r"(?<=\s)\(|\)(?=\s)", ", ", text)                      # a short pause for (a note)
    text = re.sub(r"[(){}\[\]\"“”`|]", " ", text)
    text = re.sub(rf"(?<=[A-Za-z0-9])\s*-?\s*(?=[{INDIAN}])|(?<=[{INDIAN}])-?(?=[A-Za-z0-9])", " ", text)
    text = re.sub(r"\s+([.,!?;:])", r"\1", re.sub(r"\s+", " ", text)).strip()
    text = re.sub(r",+(?=[.,!?;:])", "", text).lstrip(", ")
    words = text.split(" ")
    for i in range(1, len(words)):
        ending = re.fullmatch(r"(.*?)([.,!?;:]*)", words[i])
        if ending[1] in TAMIL_ENDINGS and re.search(r"[A-Za-z0-9]$", words[i - 1]):
            words[i] = TAMIL_ENDINGS[ending[1]] + ending[2]
    return " ".join(words)


def synthesize(text: str, voice: str) -> tuple[bytes, list[tuple[int, str]]]:
    """MP3 bytes and (start in ms, word) pairs from the online service."""
    if not get_settings().tts_enabled:
        raise SpeechUnavailable("The voice service is switched off")
    try:
        for attempt in range(ATTEMPTS):
            try:
                audio, words = asyncio.run(asyncio.wait_for(_stream(text, voice), TIMEOUT_SECONDS))
                break
            except ImportError:
                raise
            except Exception:
                if attempt + 1 == ATTEMPTS:
                    raise
    except ImportError as exc:
        logger.error("edge-tts is not installed. Run: pip install -r requirements.txt")
        raise SpeechUnavailable("The voice package is not installed on the server") from exc
    except Exception as exc:       # the library raises many kinds of network errors
        logger.warning("Speech service failed: %s: %s", type(exc).__name__, exc)
        raise SpeechUnavailable("The voice service did not answer") from exc
    if not audio:
        raise SpeechUnavailable("The voice service returned no sound")
    return audio, words


_TOKEN = re.compile(rf"[A-Za-z0-9]+|[{INDIAN}\u200c\u200d]+|[^\W_]+")


def word_marks(text: str, words: list[tuple[int, str]]) -> list[list[int]]:
    """[[start in ms, position in the text], ...] so the page knows which word is spoken.

    The voice gets some words in another form ("#" as "hash"), so both word lists
    are compared as a whole. A word without a partner gets no mark.
    """
    shown = [(m.start(), m.group().casefold()) for m in _TOKEN.finditer(text)]
    said = [(start, m.group().casefold()) for start, word in words if (m := _TOKEN.search(word))]
    same = SequenceMatcher(None, [w for _, w in said], [w for _, w in shown], autojunk=False)
    return [[said[a + i][0], shown[b + i][0]] for a, b, size in same.get_matching_blocks() for i in range(size)]


def _write(path: Path, data: bytes) -> None:
    """Write in one step, so another request never reads half a file."""
    handle, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    os.replace(temporary, path)


def _place(text: str, language: str, gender: str) -> tuple[str, str]:
    """(file name in the store, text for the voice)"""
    spoken = speakable(text)
    return hashlib.sha256(f"{VOICES[language][gender]}|{RATE}|{spoken}".encode()).hexdigest(), spoken


def is_stored(text: str, language: str, gender: str) -> bool:
    return (Path(get_settings().speech_dir) / f"{_place(text, language, gender)[0]}.json").exists()


_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def speak(text: str, language: str, gender: str, synth=synthesize) -> tuple[bytes, list[list[int]]]:
    """Audio and word marks for one sentence, from the store or the service."""
    voice = VOICES[language][gender]
    folder = Path(get_settings().speech_dir)
    name, spoken = _place(text, language, gender)
    sound, info = folder / f"{name}.mp3", folder / f"{name}.json"
    with _locks_guard:
        lock = _locks.setdefault(name, threading.Lock())
    try:
        with lock:                 # two requests for one line ask the service once
            if sound.exists() and info.exists():
                return sound.read_bytes(), json.loads(info.read_text("utf-8"))
            audio, words = synth(spoken, voice)
            marks = word_marks(text, words)
            folder.mkdir(parents=True, exist_ok=True)
            _write(sound, audio)
            _write(info, json.dumps(marks).encode())
            return audio, marks
    finally:
        _locks.pop(name, None)


def check() -> bool:
    """Try every voice once and print the result."""
    samples = {"en": "Hello students.", "ta": "வணக்கம் மாணவர்களே.", "te": "నమస్కారం విద్యార్థులారా."}
    working = 0
    for language, voices in VOICES.items():
        for gender, voice in voices.items():
            try:
                audio, _ = synthesize(samples[language], voice)
                working += 1
                print(f"OK    {voice} ({gender}), {len(audio) // 1024} KB")
            except SpeechUnavailable as exc:
                print(f"FAIL  {voice} ({gender}): {exc}. Cause: {exc.__cause__!r}")
    return working == 6


if __name__ == "__main__":
    raise SystemExit(0 if check() else 1)
