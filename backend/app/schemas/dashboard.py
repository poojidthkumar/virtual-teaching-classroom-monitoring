from datetime import datetime

from pydantic import BaseModel


class DashboardCounts(BaseModel):
    courses: int
    courses_without_syllabus: int
    topics: int
    lessons: int
    pending_approvals: int
    approved_lessons: int
    rejected_lessons: int
    enrolled_students: int       # different students in all courses


class DashboardCourse(BaseModel):
    id: int
    course_name: str
    syllabus_status: str
    topic_count: int
    lesson_count: int
    pending_count: int
    approved_count: int
    enrolled_count: int
    theme: str
    cover: str | None
    updated_at: datetime


class DashboardAlert(BaseModel):
    level: str            # "warning" or "info"
    message: str
    course_id: int | None = None


class TeacherDashboardSummary(BaseModel):
    counts: DashboardCounts
    courses: list[DashboardCourse]
    alerts: list[DashboardAlert]
