"""AI lesson generation jobs (Module 1 integration step 3, M2-P03).

One row per "Generate lessons" request, so the UI can poll its progress.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import BaseModel

JOB_QUEUED = "queued"
JOB_RUNNING = "running"
JOB_COMPLETED = "completed"
JOB_FAILED = "failed"
JOB_ACTIVE = (JOB_QUEUED, JOB_RUNNING)


class GenerationJob(BaseModel):
    __tablename__ = "generation_jobs"

    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=JOB_QUEUED)
    total_topics: Mapped[int] = mapped_column(Integer, default=0)
    done_topics: Mapped[int] = mapped_column(Integer, default=0)
    failed_topics: Mapped[int] = mapped_column(Integer, default=0)
    current_topic: Mapped[str | None] = mapped_column(String(200), default=None)
    error: Mapped[str | None] = mapped_column(Text, default=None)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
