from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import BaseModel

# Syllabus lifecycle for a course.
SYLLABUS_PENDING = "pending"      # no syllabus yet
SYLLABUS_UPLOADED = "uploaded"    # syllabus text stored, not analysed yet
SYLLABUS_ANALYZED = "analyzed"    # units/topics extracted by the AI pipeline
SYLLABUS_STATUSES = (SYLLABUS_PENDING, SYLLABUS_UPLOADED, SYLLABUS_ANALYZED)


class Course(BaseModel):
    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("teacher_id", "course_name", name="uq_course_teacher_name"),
    )

    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    course_name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    syllabus_text: Mapped[str | None] = mapped_column(Text, default=None)
    syllabus_status: Mapped[str] = mapped_column(String(20), default=SYLLABUS_PENDING)

    # Module 1 integration: deleting a course removes its topics, lessons and approvals.
    topics: Mapped[list["Topic"]] = relationship(  # noqa: F821
        back_populates="course", cascade="all, delete-orphan", passive_deletes=True
    )
