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
import tempfile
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
TIMEOUT_SECONDS = 12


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


def synthesize(text: str, voice: str) -> tuple[bytes, list[tuple[int, str]]]:
    """MP3 bytes and (start in ms, word) pairs from the online service."""
    if not get_settings().tts_enabled:
        raise SpeechUnavailable("The voice service is switched off")
    try:
        audio, words = asyncio.run(asyncio.wait_for(_stream(text, voice), TIMEOUT_SECONDS))
    except ImportError as exc:
        logger.error("edge-tts is not installed. Run: pip install -r requirements.txt")
        raise SpeechUnavailable("The voice package is not installed on the server") from exc
    except Exception as exc:       # the library raises many kinds of network errors
        logger.warning("Speech service failed: %s: %s", type(exc).__name__, exc)
        raise SpeechUnavailable("The voice service did not answer") from exc
    if not audio:
        raise SpeechUnavailable("The voice service returned no sound")
    return audio, words


def word_marks(text: str, words: list[tuple[int, str]]) -> list[list[int]]:
    """[[start in ms, position in the text], ...] so the page knows which word is spoken."""
    marks, place = [], 0
    for start, word in words:
        found = text.find(word, place)
        if found < 0:              # numbers and symbols can be read differently
            continue
        marks.append([start, found])
        place = found + len(word)
    return marks


def _write(path: Path, data: bytes) -> None:
    """Write in one step, so another request never reads half a file."""
    handle, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(handle, "wb") as file:
        file.write(data)
    os.replace(temporary, path)


def speak(text: str, language: str, gender: str, synth=synthesize) -> tuple[bytes, list[list[int]]]:
    """Audio and word marks for one sentence, from the store or the service."""
    voice = VOICES[language][gender]
    folder = Path(get_settings().speech_dir)
    name = hashlib.sha256(f"{voice}|{RATE}|{text}".encode()).hexdigest()
    sound, info = folder / f"{name}.mp3", folder / f"{name}.json"
    if sound.exists() and info.exists():
        return sound.read_bytes(), json.loads(info.read_text("utf-8"))
    audio, words = synth(text, voice)
    marks = word_marks(text, words)
    folder.mkdir(parents=True, exist_ok=True)
    _write(sound, audio)
    _write(info, json.dumps(marks).encode())
    return audio, marks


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
