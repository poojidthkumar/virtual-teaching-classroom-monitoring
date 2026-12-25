"""Class page, lesson references, teacher tasks and the logbook (review corrections, part 2)."""
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import BaseModel


class CourseLook(BaseModel):
    """Cover of a course: a template, or the teacher's own picture."""

    __tablename__ = "course_looks"

    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), unique=True)
    theme: Mapped[str] = mapped_column(String(20), default="indigo")
    cover_file: Mapped[str | None] = mapped_column(String(80), nullable=True)


class CoursePost(BaseModel):
    """Announcement of the teacher on the class page."""

    __tablename__ = "course_posts"

    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(Text)


class LessonReference(BaseModel):
    """Picture, video or page on an official website, added to a lesson by the teacher."""

    __tablename__ = "lesson_references"

    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    title: Mapped[str] = mapped_column(String(150))
    url: Mapped[str] = mapped_column(String(500))


class TeacherTask(BaseModel):
    """Task for the teacher or for the virtual teacher. Names are stored as text, so they stay in the logbook."""

    __tablename__ = "teacher_tasks"

    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    assignee: Mapped[str] = mapped_column(String(20))
    course_name: Mapped[str] = mapped_column(String(150), default="")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)          # this state is in the Google Sheet


class LogEntry(BaseModel):
    """One line of the logbook."""

    __tablename__ = "log_entries"

    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    who: Mapped[str] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(80))
    course_name: Mapped[str] = mapped_column(String(150), default="")
    detail: Mapped[str] = mapped_column(String(300), default="")
    sent: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
