"""Health of the services and classroom devices for the administrator (M2-P06). No key or link is ever returned."""
import logging
import shutil
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.device import DeviceStatus
from app.schemas.admin import DeviceOut
from app.services import logbook
from app.services.llm_client import LLMAuthError, LLMBusyError, call_llm
from app.services.speech import VOICES, SpeechUnavailable

logger = logging.getLogger("app.health")

DEVICES = {"camera": "Classroom camera", "microphone": "Microphone", "speaker": "Speaker", "hologram_fan": "Hologram fan"}
TOO_OLD = timedelta(hours=24)       # after this a device counts as not checked
LOW_SPACE_MB = 500


def _out(kind: str, name: str, status: str, message: str, checked_at: datetime | None = None) -> DeviceOut:
    return DeviceOut(kind=kind, name=name, status=status, message=message, checked_at=checked_at)


def ask_llm_once(messages: list[dict]) -> str:
    """One question without waiting for a model that has reached its limit."""
    def do_not_wait(seconds: float) -> None:
        raise LLMBusyError(seconds)
    return call_llm(messages, sleep=do_not_wait)


def _database(db: Session) -> DeviceOut:
    start = time.perf_counter()
    db.execute(text("SELECT 1"))
    kind = "MySQL" if db.get_bind().dialect.name == "mysql" else "SQLite"
    return _out("database", "Database", "ok", f"{kind} answers in {(time.perf_counter() - start) * 1000:.0f} ms")


def _storage() -> DeviceOut:
    free = shutil.disk_usage(Path.cwd()).free // 1_000_000
    size = f"{free / 1000:.1f} GB free"
    if free < LOW_SPACE_MB:
        return _out("storage", "Storage", "problem", f"Only {size}. Voices and pictures need space")
    return _out("storage", "Storage", "ok", size)


def _ai(ask: Callable | None) -> DeviceOut:
    settings = get_settings()
    name = "AI (lessons and translations)"
    if not settings.llm_api_key:
        return _out("ai", name, "off", "LLM_API_KEY is not set in .env")
    if ask is None:
        return _out("ai", name, "unknown", f"Key is set, model {settings.llm_model}. Start the full check to test it")
    try:
        ask([{"role": "user", "content": "Reply with the word OK."}])
    except (LLMAuthError, LLMBusyError) as exc:
        return _out("ai", name, "problem", str(exc))
    except requests.RequestException:
        return _out("ai", name, "problem", "The AI service cannot be reached. Check the internet connection")
    except Exception as exc:
        logger.warning("AI check failed: %s", type(exc).__name__)
        return _out("ai", name, "problem", "The AI service gave no usable answer")
    return _out("ai", name, "ok", "The AI answers", datetime.now(timezone.utc))


def _voice(synth: Callable | None) -> DeviceOut:
    if not get_settings().tts_enabled:
        return _out("voice", "Voice of the teacher", "off", "TTS_ENABLED is false in .env")
    if synth is None:
        return _out("voice", "Voice of the teacher", "unknown", "Switched on. Start the full check to test it")
    try:
        synth("Hello students.", VOICES["en"]["male"])
    except SpeechUnavailable:
        return _out("voice", "Voice of the teacher", "problem", "The voice service cannot be reached. Lessons use the voice of the browser")
    return _out("voice", "Voice of the teacher", "ok", "The voice service answers", datetime.now(timezone.utc))


def _sheet() -> DeviceOut:
    name = "Logbook in Google Sheets"
    if not logbook.configured():
        return _out("sheet", name, "off", "Not connected. The logbook works without it")
    if logbook.sheet["error"]:
        return _out("sheet", name, "problem", logbook.sheet["error"])
    return _out("sheet", name, "ok", "Connected") if logbook.sheet["link"] else _out("sheet", name, "unknown", "Nothing was sent since the start")


def services(db: Session, ask: Callable | None = None, synth: Callable | None = None) -> list[DeviceOut]:
    """Without ask and synth nothing is sent to an online service."""
    return [_database(db), _ai(ask), _voice(synth), _storage(), _sheet()]


def devices(db: Session) -> list[DeviceOut]:
    known = {d.kind: d for d in db.scalars(select(DeviceStatus))}
    result = []
    for kind, name in DEVICES.items():
        d = known.get(kind)
        if d is None:
            result.append(_out(kind, name, "unknown", "Not checked yet"))
        elif datetime.now(timezone.utc) - d.checked_at > TOO_OLD:
            result.append(_out(kind, name, "unknown", "The last check is older than a day", d.checked_at))
        else:
            result.append(_out(kind, name, "ok" if d.working else "problem", d.detail or ("Working" if d.working else "Not working"), d.checked_at))
    return result
