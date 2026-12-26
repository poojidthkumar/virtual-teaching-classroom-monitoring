"""Classroom sessions, detected events and student questions (M2-G06; SDD tables TB-04 and TB-05).

No video, audio, face data or student number of an event is stored (SRS NFR-04, DR-04).
"""
from datetime import datetime

from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import BaseModel, UtcDateTime


class ClassroomSession(BaseModel):
    """One monitored class. Names are copied, so a report stays readable after the course is removed."""

    __tablename__ = "classroom_sessions"

    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), index=True)
    lesson_id: Mapped[int | None] = mapped_column(ForeignKey("lessons.id", ondelete="SET NULL"))
    course_name: Mapped[str] = mapped_column(String(150))
    lesson_title: Mapped[str] = mapped_column(String(255), default="")
    source: Mapped[str] = mapped_column(String(10), default="camera")       # camera, or demo = invented detections
    started_at: Mapped[datetime] = mapped_column(UtcDateTime(), index=True)
    last_seen_at: Mapped[datetime] = mapped_column(UtcDateTime())           # last sign of life of the monitoring page
    ended_at: Mapped[datetime | None] = mapped_column(UtcDateTime(), default=None)
    students: Mapped[int | None] = mapped_column(Integer, default=None)     # most students in view at one time


class ClassroomEvent(BaseModel):
    __tablename__ = "classroom_events"

    session_id: Mapped[int] = mapped_column(ForeignKey("classroom_sessions.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(30))
    event_time: Mapped[datetime] = mapped_column(UtcDateTime())
    confidence: Mapped[float] = mapped_column(Numeric(4, 2, asdecimal=False))
    details: Mapped[str | None] = mapped_column(String(255), default=None)


class Question(BaseModel):
    """Doubt of a student and the AI answer. Written by the doubt API of Module 5; the report reads it."""

    __tablename__ = "questions"

    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("classroom_sessions.id", ondelete="SET NULL"), index=True)
    question_text: Mapped[str] = mapped_column(Text)
    answer_text: Mapped[str | None] = mapped_column(Text, default=None)
    asked_at: Mapped[datetime] = mapped_column(UtcDateTime())
