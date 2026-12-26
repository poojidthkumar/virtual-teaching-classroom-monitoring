"""How the AI writes the lessons of a course: one row per course.

A separate table, so existing databases get it at the next start without a migration.
"""
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import BaseModel


class TeachingOptions(BaseModel):
    __tablename__ = "teaching_options"

    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), unique=True)
    method: Mapped[str] = mapped_column(String(20), default="standard")
    quiz_questions: Mapped[int] = mapped_column(Integer, default=3)
    quiz_level: Mapped[str] = mapped_column(String(10), default="mixed")


class OwnTeachingMethod(BaseModel):
    """The teacher's own description of how to teach a course (method "own")."""

    __tablename__ = "own_teaching_methods"

    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), unique=True)
    text: Mapped[str] = mapped_column(Text)
