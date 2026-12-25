"""Logbook of all teachers and of the virtual teacher, copied to a Google Sheet.

Every entry is first stored in the database. When LOGBOOK_SHEET_URL is set, a
background thread sends new entries to the Google Apps Script of the sheet
(poojidth/m2-dashboard-apis/logbook). Without internet they wait and are sent
later; the script skips an entry it already has.
"""
import logging
import threading
from datetime import timezone

import requests
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.classroom import LogEntry, TeacherTask
from app.models.user import User

logger = logging.getLogger("app.logbook")

TEACHER, VIRTUAL = "Teacher", "Virtual teacher"
BATCH = 100
RETRY_SECONDS = 60
_new = threading.Event()
sheet = {"link": "", "error": ""}


def record(db, teacher_id: int, action: str, course: str = "", detail: str = "", who: str = TEACHER) -> None:
    """Add a line; it is saved together with the change it describes."""
    db.add(LogEntry(teacher_id=teacher_id, who=who, action=action, course_name=course[:150], detail=detail[:300]))
    _new.set()


def task_changed() -> None:
    _new.set()


def configured() -> bool:
    settings = get_settings()
    return bool(settings.logbook_sheet_url and settings.logbook_sheet_key)


def _time(value) -> str:
    return value.replace(tzinfo=value.tzinfo or timezone.utc).isoformat() if value else ""


def send_new(post=requests.post) -> int:
    """Send one batch to the sheet. Returns how many rows were sent."""
    with SessionLocal() as db:
        entries = db.execute(select(LogEntry, User.name).join(User, User.id == LogEntry.teacher_id)
                             .where(LogEntry.sent.is_(False)).order_by(LogEntry.id).limit(BATCH)).all()
        tasks = db.execute(select(TeacherTask, User.name).join(User, User.id == TeacherTask.teacher_id)
                           .where(TeacherTask.sent.is_(False)).order_by(TeacherTask.id).limit(BATCH)).all()
        if not entries and not tasks and sheet["link"]:
            return 0
        settings = get_settings()
        body = {
            "key": settings.logbook_sheet_key,
            "log": [[f"L{e.id}", _time(e.created_at), name, e.who, e.action, e.course_name, e.detail] for e, name in entries],
            "tasks": [[f"T{t.id}", name, t.assignee, t.title, t.course_name, t.due_date.isoformat() if t.due_date else "",
                       "Done" if t.done_at else "Open", _time(t.done_at)] for t, name in tasks],
        }
        done = [(t.id, t.done_at) for t, _ in tasks]
        db.rollback()                       # no open transaction while the internet is used
        answer = post(settings.logbook_sheet_url, json=body, timeout=30)
        answer.raise_for_status()
        try:
            result = answer.json()
        except ValueError as exc:           # a Google sign-in page instead of the script
            raise RuntimeError("The Apps Script is not open to the server. Deploy it with access: Anyone") from exc
        if not result.get("ok"):
            raise RuntimeError(result.get("error") or "The Google Sheet did not accept the entries")
        sheet.update(link=str(result.get("link", "")), error="")
        for entry, _ in entries:
            entry.sent = True
        for task_id, done_at in done:
            task = db.get(TeacherTask, task_id)
            if task is not None and task.done_at == done_at:         # not changed meanwhile
                task.sent = True
        db.commit()
        return len(entries) + len(tasks)


def _run(stop: threading.Event) -> None:
    while not stop.is_set():
        _new.clear()
        try:
            while send_new() >= BATCH:
                pass
        except Exception as exc:            # no internet, wrong link: try again later
            sheet["error"] = str(exc) if isinstance(exc, RuntimeError) else "The Google Sheet cannot be reached now. Entries are kept and sent later."
            logger.warning("Logbook was not sent to the Google Sheet: %s", type(exc).__name__)
        _new.wait(RETRY_SECONDS)
        stop.wait(1)                        # the change that woke us is committed by now


def start() -> threading.Event | None:
    """Start the background copy. Set the returned event to stop it."""
    if not configured():
        return None
    stop = threading.Event()
    threading.Thread(target=_run, args=(stop,), name="logbook", daemon=True).start()
    return stop


def stop(event: threading.Event | None) -> None:
    if event is not None:
        event.set()
        _new.set()
