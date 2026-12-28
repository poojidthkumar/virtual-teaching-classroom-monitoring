"""Classroom sessions, the events API and the data of the reports (M2-G06).

A teacher works with the own sessions. An administrator can watch and read all of them.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.courses import _get_own_course
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_ADMIN, ROLE_TEACHER
from app.db.session import get_db
from app.models.course import Course
from app.models.lesson import Lesson, Topic
from app.models.monitoring import ClassroomEvent, ClassroomSession, Question
from app.models.user import User
from app.schemas.monitoring import (
    EventIn,
    EventOut,
    LiveEvents,
    ReportDoubt,
    ReportsOut,
    ReportSession,
    SessionOut,
    SessionStart,
    SessionUpdate,
)
from app.services.logbook import record

router = APIRouter(prefix="/api", tags=["monitoring"],
                   dependencies=[Depends(require_roles(ROLE_TEACHER, ROLE_ADMIN))], responses=AUTH_RESPONSES)

SILENT = timedelta(minutes=2)            # a session without a sign of life for this long is over
CLOCK_DIFFERENCE = timedelta(minutes=2)  # the clock of the camera computer may be a little wrong
MAX_EVENTS = 200                         # in one request
MAX_SESSIONS = 500                       # in the report
MAX_DOUBTS = 1000


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _end(session: ClassroomSession) -> datetime | None:
    """End of the session; None while it is running. A closed browser or a power cut has no "ended" message."""
    if session.ended_at is None and _now() - session.last_seen_at > SILENT:
        return session.last_seen_at
    return session.ended_at


def _own_session(db: Session, session_id: int, user: User) -> ClassroomSession:
    session = db.get(ClassroomSession, session_id)
    if session is None or session.teacher_id != user.id:
        raise HTTPException(404, "Session not found")
    return session


def _running_session(db: Session, session_id: int, user: User) -> ClassroomSession:
    session = _own_session(db, session_id, user)
    if session.ended_at is not None:
        raise HTTPException(409, "This session has ended")
    return session


@router.post("/sessions", response_model=SessionOut, status_code=201,
             responses={404: {"description": "Not your course or lesson"}})
def start_session(payload: SessionStart, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Start monitoring a class. An older session of the teacher that is still open is ended."""
    course = _get_own_course(payload.course_id, current_user, db)
    title = ""
    if payload.lesson_id is not None:
        title = db.scalar(select(Lesson.lesson_title).join(Topic, Topic.id == Lesson.topic_id)
                          .where(Lesson.id == payload.lesson_id, Topic.course_id == course.id))
        if title is None:
            raise HTTPException(404, "Lesson not found in this course")
    for old in db.scalars(select(ClassroomSession).where(
            ClassroomSession.teacher_id == current_user.id, ClassroomSession.ended_at.is_(None))):
        old.ended_at = old.last_seen_at
    now = _now()
    session = ClassroomSession(teacher_id=current_user.id, course_id=course.id, lesson_id=payload.lesson_id,
                               course_name=course.course_name, lesson_title=title, source=payload.source,
                               started_at=now, last_seen_at=now)
    db.add(session)
    record(db, current_user.id, "Monitoring started", course.course_name, title)
    db.commit()
    db.refresh(session)
    return session


@router.patch("/sessions/{session_id}", response_model=SessionOut,
              responses={404: {"description": "Session not found"}, 409: {"description": "Session has ended"}})
def update_session(session_id: int, payload: SessionUpdate, current_user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    """Sign of life of the monitoring page, with the students in view; or the end of the session."""
    session = _running_session(db, session_id, current_user)
    session.last_seen_at = _now()
    if payload.students is not None:
        session.students = max(session.students or 0, payload.students)
    if payload.ended:
        session.ended_at = session.last_seen_at
    db.commit()
    return session


@router.delete("/sessions/{session_id}", status_code=204, responses={404: {"description": "Session not found"}})
def remove_session(session_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove a session with its events, for example a demo."""
    db.delete(_own_session(db, session_id, current_user))
    db.commit()
    return Response(status_code=204)


@router.post("/events", status_code=201, responses={404: {"description": "Session not found"}, 409: {"description": "Session has ended"}})
def add_events(payload: EventIn | list[EventIn], current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)) -> dict[str, int]:
    """Store one event, or up to 200 at once. Used by the monitoring page and later by the YOLO service."""
    events = payload if isinstance(payload, list) else [payload]
    if not 1 <= len(events) <= MAX_EVENTS:
        raise HTTPException(422, f"Send 1 to {MAX_EVENTS} events in one request")
    now = _now()
    for session_id in {e.session_id for e in events}:
        session = _own_session(db, session_id, current_user)
        # The last events of a class may arrive just after its end, when the page is closed.
        if session.ended_at is not None and now - session.ended_at > SILENT:
            raise HTTPException(409, "This session has ended")
        latest = (session.ended_at or now) + CLOCK_DIFFERENCE
        for e in events:
            if e.session_id == session_id and not session.started_at - CLOCK_DIFFERENCE <= e.event_time <= latest:
                raise HTTPException(422, "The time of an event is outside its session. Check the clock of the computer")
        if session.ended_at is None:
            session.last_seen_at = now
    db.add_all(ClassroomEvent(**e.model_dump()) for e in events)
    db.commit()
    return {"saved": len(events)}


@router.get("/events/live", response_model=LiveEvents)
def live_events(after: int = 0, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The class that is running now and its events with an id above `after`, oldest first."""
    query = select(ClassroomSession).where(ClassroomSession.ended_at.is_(None), ClassroomSession.last_seen_at >= _now() - SILENT)
    if current_user.role != ROLE_ADMIN:
        query = query.where(ClassroomSession.teacher_id == current_user.id)
    session = db.scalar(query.order_by(ClassroomSession.id.desc()).limit(1))
    if session is None:
        return LiveEvents(session=None, events=[])
    newest = db.scalars(select(ClassroomEvent).where(ClassroomEvent.session_id == session.id, ClassroomEvent.id > after)
                        .order_by(ClassroomEvent.id.desc()).limit(1000)).all()
    return LiveEvents(session=SessionOut.model_validate(session), events=[EventOut.model_validate(e) for e in reversed(newest)])


@router.get("/reports", response_model=ReportsOut)
def reports(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The last 500 sessions with their event totals, and the last 1000 doubts of the students. No student names."""
    query = select(ClassroomSession)
    if current_user.role != ROLE_ADMIN:
        query = query.where(ClassroomSession.teacher_id == current_user.id)
    sessions = db.scalars(query.order_by(ClassroomSession.started_at.desc()).limit(MAX_SESSIONS)).all()
    ids = [s.id for s in sessions]
    totals: dict[int, dict[str, int]] = defaultdict(dict)
    for session_id, kind, count in db.execute(
            select(ClassroomEvent.session_id, ClassroomEvent.event_type, func.count(ClassroomEvent.id))
            .where(ClassroomEvent.session_id.in_(ids)).group_by(ClassroomEvent.session_id, ClassroomEvent.event_type)):
        totals[session_id][kind] = count
    doubt_query = select(Question, Lesson.lesson_title, Course.course_name).join(Lesson, Lesson.id == Question.lesson_id).join(
        Topic, Topic.id == Lesson.topic_id).join(Course, Course.id == Topic.course_id)
    if current_user.role != ROLE_ADMIN:
        doubt_query = doubt_query.where(Course.teacher_id == current_user.id)
    doubts = db.execute(doubt_query.order_by(Question.asked_at.desc()).limit(MAX_DOUBTS)).all()
    return ReportsOut(
        sessions=[ReportSession(
            id=str(s.id), course=s.course_name, lesson=s.lesson_title or s.course_name, source=s.source, started_at=s.started_at,
            ended_at=_end(s), students=s.students,
            events={"hand_raise": 0, "speaking": 0, "mobile_phone": 0} | totals[s.id]) for s in sessions],
        doubts=[ReportDoubt(id=str(q.id), session_id=str(q.session_id) if q.session_id else None, course=course, topic=title, question=q.question_text,
                            answer=q.answer_text, asked_at=q.asked_at) for q, title, course in doubts])
