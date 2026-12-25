"""Teacher Dashboard summary API (M2-P02).

One request gives the dashboard everything it shows: counts for the stats
cards, the teacher's courses with lesson progress, and alerts that need the
teacher's attention. Classroom (camera) alerts are added in Module 4.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.api.classroom import course_looks
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.course import SYLLABUS_PENDING, Course
from app.models.enrollment import Enrollment
from app.models.lesson import (
    LESSON_APPROVED,
    LESSON_AWAITING_REVIEW,
    LESSON_REJECTED,
    Lesson,
    LessonApproval,
    Topic,
)
from app.models.user import User
from app.schemas.dashboard import (
    DashboardAlert,
    DashboardCounts,
    DashboardCourse,
    TeacherDashboardSummary,
)

router = APIRouter(
    prefix="/api/teacher/dashboard",
    tags=["teacher dashboard"],
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
    responses=AUTH_RESPONSES,
)

MAX_COURSES = 20


def _course_rows(db: Session, teacher_id: int):
    """Per course: topic, lesson, pending and approved counts (one query)."""
    status = LessonApproval.status
    pending = func.sum(case((status.in_(LESSON_AWAITING_REVIEW), 1), else_=0))
    approved = func.sum(case((status == LESSON_APPROVED, 1), else_=0))
    rejected = func.sum(case((status == LESSON_REJECTED, 1), else_=0))
    query = (
        select(
            Course,
            func.count(func.distinct(Topic.id)).label("topics"),
            func.count(func.distinct(Lesson.id)).label("lessons"),
            func.coalesce(pending, 0).label("pending"),
            func.coalesce(approved, 0).label("approved"),
            func.coalesce(rejected, 0).label("rejected"),
        )
        .outerjoin(Topic, Topic.course_id == Course.id)
        .outerjoin(Lesson, Lesson.topic_id == Topic.id)
        .outerjoin(LessonApproval, LessonApproval.lesson_id == Lesson.id)
        .where(Course.teacher_id == teacher_id)
        .group_by(Course.id)
        .order_by(Course.updated_at.desc(), Course.id.desc())
    )
    return db.execute(query).all()


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


@router.get("/summary", response_model=TeacherDashboardSummary)
def teacher_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = _course_rows(db, current_user.id)
    own = select(Course.id).where(Course.teacher_id == current_user.id)
    enrolled = dict(db.execute(select(Enrollment.course_id, func.count(Enrollment.id))
                               .where(Enrollment.course_id.in_(own)).group_by(Enrollment.course_id)).all())
    looks = course_looks(db, list(db.scalars(own)))
    students = db.scalar(select(func.count(func.distinct(Enrollment.student_id))).where(Enrollment.course_id.in_(own)))

    courses: list[DashboardCourse] = []
    alerts: list[DashboardAlert] = []
    totals = dict(topics=0, lessons=0, pending=0, approved=0, rejected=0, no_syllabus=0)

    for course, topics, lessons, pending, approved, rejected in rows:
        totals["topics"] += topics
        totals["lessons"] += lessons
        totals["pending"] += pending
        totals["approved"] += approved
        totals["rejected"] += rejected
        if course.syllabus_status == SYLLABUS_PENDING:
            totals["no_syllabus"] += 1
            alerts.append(DashboardAlert(
                level="info",
                message=f"Upload a syllabus for {course.course_name} to start lesson generation.",
                course_id=course.id,
            ))
        if pending:
            alerts.append(DashboardAlert(
                level="warning",
                message=f"{_plural(pending, 'lesson')} in {course.course_name} waiting for your review.",
                course_id=course.id,
            ))
        if rejected:
            alerts.append(DashboardAlert(
                level="info",
                message=f"{_plural(rejected, 'rejected lesson')} in {course.course_name} can be regenerated.",
                course_id=course.id,
            ))
        if len(courses) < MAX_COURSES:
            courses.append(DashboardCourse(
                id=course.id,
                course_name=course.course_name,
                syllabus_status=course.syllabus_status,
                topic_count=topics,
                lesson_count=lessons,
                pending_count=pending,
                approved_count=approved,
                enrolled_count=enrolled.get(course.id, 0),
                theme=looks[course.id].theme, cover=looks[course.id].cover,
                updated_at=course.updated_at,
            ))

    # Review work first, then reminders.
    alerts.sort(key=lambda a: 0 if a.level == "warning" else 1)

    return TeacherDashboardSummary(
        counts=DashboardCounts(
            courses=len(rows),
            courses_without_syllabus=totals["no_syllabus"],
            topics=totals["topics"],
            lessons=totals["lessons"],
            pending_approvals=totals["pending"],
            approved_lessons=totals["approved"],
            rejected_lessons=totals["rejected"],
            enrolled_students=students or 0,
        ),
        courses=courses,
        alerts=alerts,
    )
