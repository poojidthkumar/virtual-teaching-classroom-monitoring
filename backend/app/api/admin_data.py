"""Database console of the administrator: create, read, update and delete records of every table.

Accounts are not here: they have own rules and password handling (admin.py). Every value is checked against
its column, keys are checked by the database, and columns that the application depends on are read only.
"""
import json
import logging
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, TypeAdapter, ValidationError
from sqlalchemy import Text, cast, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_ADMIN
from app.db.base import Base
from app.db.session import get_db
from app.models.course import SYLLABUS_STATUSES
from app.models.lesson import LESSON_STATUSES
from app.models.user import User
from app.schemas.lesson import LessonContent
from app.services.official_sites import check_official

logger = logging.getLogger("app.admin")

router = APIRouter(prefix="/api/admin/tables", tags=["admin"], dependencies=[Depends(require_roles(ROLE_ADMIN))], responses=AUTH_RESPONSES)

LABELS = {
    "courses": "Courses", "topics": "Topics", "lessons": "Lessons", "approval_status": "Lesson approvals", "lesson_translations": "Translations",
    "lesson_references": "Lesson references", "enrollments": "Enrollments", "lesson_progress": "Lesson progress", "lesson_positions": "Lesson positions",
    "teaching_options": "Teaching options", "own_teaching_methods": "Own teaching methods", "generation_jobs": "AI jobs", "course_looks": "Course covers",
    "course_posts": "Announcements", "teacher_tasks": "Teacher tasks", "log_entries": "Logbook", "classroom_sessions": "Class sessions",
    "classroom_events": "Class events", "questions": "Student questions", "device_status": "Devices",
}
MODELS = {m.class_.__tablename__: m.class_ for m in Base.registry.mappers if m.class_ is not User}
READ_ONLY = {"id", "created_at", "updated_at", "cover_file", "source_hash"}     # cover_file is a name of a file on the server
CHOICES = {
    ("courses", "syllabus_status"): SYLLABUS_STATUSES, ("approval_status", "status"): LESSON_STATUSES,
    ("generation_jobs", "status"): ("completed", "failed"), ("classroom_sessions", "source"): ("camera", "demo"),
    ("classroom_events", "event_type"): ("hand_raise", "speaking", "mobile_phone"), ("lesson_references", "kind"): ("image", "video", "link"),
    ("lesson_translations", "language"): ("ta", "te"), ("device_status", "kind"): ("camera", "microphone", "speaker", "hologram_fan"),
    ("teaching_options", "method"): ("standard", "story", "practical", "questions", "exam", "simple", "own"),
    ("teaching_options", "quiz_level"): ("mixed", "easy", "medium", "hard"),
}
RANGES = {("teaching_options", "quiz_questions"): (1, 10), ("classroom_events", "confidence"): (0, 1)}
SHORT = 140


class ColumnOut(BaseModel):
    name: str
    type: str               # text, long, number, decimal, yesno, date, time
    required: bool
    read_only: bool
    choices: list[str] | None = None
    max_length: int | None = None
    refers_to: str | None = None


class TableOut(BaseModel):
    name: str
    label: str
    rows: int
    columns: list[ColumnOut]


class RowsOut(BaseModel):
    total: int
    rows: list[dict]


def _model(table: str):
    if table not in MODELS:
        raise HTTPException(404, "Table not found")
    return MODELS[table]


def _columns(table: str) -> list[ColumnOut]:
    result = []
    for c in sorted(_model(table).__table__.columns, key=lambda c: c.name != "id"):        # id first
        kind = c.type.python_type
        name = {bool: "yesno", int: "number", float: "decimal", Decimal: "decimal", date: "date", datetime: "time"}.get(kind, "long" if isinstance(c.type, Text) else "text")
        target = next(iter(c.foreign_keys), None)
        result.append(ColumnOut(
            name=c.name, type=name, read_only=c.name in READ_ONLY, required=not c.nullable and c.default is None and c.name not in READ_ONLY,
            choices=list(CHOICES[table, c.name]) if (table, c.name) in CHOICES else None, max_length=getattr(c.type, "length", None),
            refers_to=target.target_fullname.split(".")[0] if target else None))
    return result


def _row(record, short: bool) -> dict:
    row = {}
    for c in record.__table__.columns:
        value = getattr(record, c.name)
        if short and isinstance(value, str) and len(value) > SHORT:
            value = value[:SHORT] + "…"
        row[c.name] = value
    return row


def _record(db: Session, table: str, row_id: int):
    record = db.get(_model(table), row_id)
    if record is None:
        raise HTTPException(404, "Record not found")
    return record


def _value(table: str, column, info: ColumnOut, value):
    def wrong(reason: str):
        return HTTPException(422, f"{info.name}: {reason}")

    if value is None or (value == "" and info.type not in ("text", "long")):
        if column.nullable:
            return None
        raise wrong("a value is needed")
    kind = {"yesno": bool, "number": int, "decimal": float, "date": date, "time": datetime}.get(info.type, str)
    try:
        value = TypeAdapter(kind).validate_python(value)
    except ValidationError:
        raise wrong({"yesno": "choose yes or no", "number": "a whole number is needed", "decimal": "a number is needed",
                     "date": "a date is needed, as 2026-12-31", "time": "a date and time is needed"}.get(info.type, "a text is needed"))
    if isinstance(value, datetime) and value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        value = value.strip()
        if not value and info.required:
            raise wrong("a value is needed")
        if info.max_length and len(value) > info.max_length:
            raise wrong(f"at most {info.max_length} characters")
    if info.choices and value not in info.choices:
        raise wrong(f"choose one of {', '.join(info.choices)}")
    low, high = RANGES.get((table, info.name), (None, None))
    if low is not None and not low <= value <= high:
        raise wrong(f"choose {low} to {high}")
    if (table, info.name) == ("lesson_references", "url"):
        try:
            value = check_official(value)
        except ValueError as exc:
            raise wrong(str(exc))
    if value and (table, info.name) in (("lessons", "lesson_content"), ("lesson_translations", "sentences")):
        try:
            data = json.loads(value)
            if table == "lessons":
                LessonContent(**data)
            elif not all(isinstance(s, dict) and isinstance(s.get("source"), str) and isinstance(s.get("text"), str) for s in data):
                raise ValueError
        except (ValueError, TypeError):
            raise wrong("this is not a valid lesson package (JSON). Use Lesson Review to edit a lesson")
    return value


def _write(db: Session, table: str, record, values: dict) -> dict:
    columns = {c.name: c for c in _columns(table)}
    for name in values:
        if name not in columns or columns[name].read_only:
            raise HTTPException(422, f"{name} cannot be changed")
    for name, value in values.items():
        setattr(record, name, _value(table, record.__table__.columns[name], columns[name], value))
    if table == "approval_status" and "status" in values:
        record.approved_at = (record.approved_at or datetime.now(timezone.utc)) if record.status == "approved" else None
    db.add(record)
    _save(db)
    return _row(record, short=False)


def _save(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        reason = str(exc.orig).lower()
        if "unique" in reason or "duplicate" in reason:
            raise HTTPException(409, "A record with these values already exists")
        raise HTTPException(409, "A linked record does not exist, or other records still need this one")


@router.get("", response_model=list[TableOut])
def list_tables(db: Session = Depends(get_db)):
    return [TableOut(name=name, label=LABELS.get(name, name), rows=db.scalar(select(func.count()).select_from(MODELS[name])), columns=_columns(name))
            for name in sorted(MODELS, key=lambda n: list(LABELS).index(n) if n in LABELS else 99)]


@router.get("/{table}/rows", response_model=RowsOut)
def list_rows(table: str, search: str = Query("", max_length=100), limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
              db: Session = Depends(get_db)):
    """Newest first. Long texts are shortened; one record is read in full."""
    model = _model(table)
    query = select(model)
    if search.strip():
        query = query.where(or_(*(cast(c, Text).icontains(search.strip(), autoescape=True) for c in model.__table__.columns)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    return RowsOut(total=total, rows=[_row(r, short=True) for r in db.scalars(query.order_by(model.id.desc()).limit(limit).offset(offset))])


@router.get("/{table}/rows/{row_id}")
def read_row(table: str, row_id: int, db: Session = Depends(get_db)) -> dict:
    return _row(_record(db, table, row_id), short=False)


@router.post("/{table}/rows", status_code=201, responses={409: {"description": "Duplicate, or a linked record is missing"}})
def create_row(table: str, values: dict, admin: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = _model(table)
    missing = [c.name for c in _columns(table) if c.required and values.get(c.name) in (None, "")]
    if missing:
        raise HTTPException(422, f"Fill in: {', '.join(missing)}")
    row = _write(db, table, model(), values)
    logger.info("Admin %s created %s %s", admin.id, table, row["id"])
    return row


@router.patch("/{table}/rows/{row_id}", responses={409: {"description": "Duplicate, or a linked record is missing"}})
def update_row(table: str, row_id: int, values: dict, admin: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    row = _write(db, table, _record(db, table, row_id), values)
    logger.info("Admin %s changed %s %s: %s", admin.id, table, row_id, ", ".join(sorted(values)))
    return row


@router.delete("/{table}/rows/{row_id}", status_code=204, responses={409: {"description": "Other records need it"}})
def delete_row(table: str, row_id: int, admin: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete one record with everything that belongs to it, for example a course with its topics and lessons."""
    db.delete(_record(db, table, row_id))
    _save(db)
    logger.info("Admin %s deleted %s %s", admin.id, table, row_id)
    return Response(status_code=204)
