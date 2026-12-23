"""Topics, lessons and lesson approval (Module 1 integration, step 1).

Based on Karthikeyan's design (karthikeyan/m1-database/ddl-scripts/
M1-K03_topics_lessons_approval.sql), adapted to the backend conventions:
`id` primary keys, lower-case status values, timestamps from BaseModel.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import BaseModel

# Lesson review lifecycle. Students only ever see APPROVED lessons.
LESSON_DRAFT = "draft"          # generated, the teacher can edit it
LESSON_PENDING = "pending"      # submitted for review
LESSON_APPROVED = "approved"    # published and locked
LESSON_REJECTED = "rejected"    # sent back with feedback
LESSON_STATUSES = (LESSON_DRAFT, LESSON_PENDING, LESSON_APPROVED, LESSON_REJECTED)
# Lessons that still need the teacher's action.
LESSON_AWAITING_REVIEW = (LESSON_DRAFT, LESSON_PENDING)


class Topic(BaseModel):
    __tablename__ = "topics"
    __table_args__ = (
        UniqueConstraint("course_id", "topic_name", name="uq_topic_course_name"),
    )

    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )
    unit_name: Mapped[str] = mapped_column(String(150))
    topic_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    learning_objectives: Mapped[str | None] = mapped_column(Text, default=None)

    course: Mapped["Course"] = relationship(back_populates="topics")  # noqa: F821
    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="topic", cascade="all, delete-orphan", passive_deletes=True
    )


class Lesson(BaseModel):
    __tablename__ = "lessons"

    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"), index=True
    )
    lesson_title: Mapped[str] = mapped_column(String(200))
    lesson_content: Mapped[str | None] = mapped_column(Text, default=None)
    learning_objectives: Mapped[str | None] = mapped_column(Text, default=None)
    generated_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )

    topic: Mapped[Topic] = relationship(back_populates="lessons")
    approval: Mapped["LessonApproval | None"] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )


class LessonApproval(BaseModel):
    """One review record per lesson (table name from the team DDL)."""

    __tablename__ = "approval_status"

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), unique=True
    )
    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[str] = mapped_column(String(20), default=LESSON_DRAFT, index=True)
    feedback: Mapped[str | None] = mapped_column(Text, default=None)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    lesson: Mapped[Lesson] = relationship(back_populates="approval")


class LessonTranslation(BaseModel):
    """AI translation of an approved lesson script, made once per language."""

    __tablename__ = "lesson_translations"
    __table_args__ = (UniqueConstraint("lesson_id", "language", name="uq_translation_lesson_language"),)

    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    language: Mapped[str] = mapped_column(String(5))
    source_hash: Mapped[str] = mapped_column(String(64))     # the script it was made from
    sentences: Mapped[str] = mapped_column(Text)             # JSON list of {"source", "text"}
