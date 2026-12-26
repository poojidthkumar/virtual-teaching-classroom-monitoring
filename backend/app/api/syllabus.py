"""Syllabus upload and topic extraction (Module 1 integration, step 2).

The teacher uploads a PDF / DOCX / TXT file or pastes the syllabus text.
The backend extracts the text, splits it into units and topics, and stores
the topics in the database. The uploaded file itself is not kept.
"""
from collections import OrderedDict

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.courses import _get_own_course
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.course import SYLLABUS_ANALYZED, Course
from app.models.lesson import LESSON_APPROVED, Lesson, LessonApproval, Topic
from app.models.user import User
from app.schemas.course import MAX_SYLLABUS_CHARS
from app.schemas.syllabus import CourseTopicsOut, TopicOut, UnitOut
from app.services.logbook import record
from app.services.syllabus_parser import SyllabusError, extract_text, parse_units

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

router = APIRouter(
    prefix="/api/teacher/courses",
    tags=["syllabus"],
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
    responses={**AUTH_RESPONSES, 404: {"description": "Course not found"}},
)


def course_topics(db: Session, course: Course) -> CourseTopicsOut:
    lesson_counts = dict(
        db.execute(
            select(Lesson.topic_id, func.count(Lesson.id))
            .join(Topic, Topic.id == Lesson.topic_id)
            .where(Topic.course_id == course.id)
            .group_by(Lesson.topic_id)
        ).all()
    )
    published = set(db.scalars(
        select(Lesson.topic_id).join(LessonApproval, LessonApproval.lesson_id == Lesson.id)
        .join(Topic, Topic.id == Lesson.topic_id)
        .where(Topic.course_id == course.id, LessonApproval.status == LESSON_APPROVED)
    ))
    topics = db.scalars(select(Topic).where(Topic.course_id == course.id).order_by(Topic.id)).all()
    units: "OrderedDict[str, list[TopicOut]]" = OrderedDict()
    for t in topics:
        units.setdefault(t.unit_name, []).append(
            TopicOut(id=t.id, topic_name=t.topic_name, lesson_count=lesson_counts.get(t.id, 0), published=t.id in published)
        )
    return CourseTopicsOut(
        course_id=course.id,
        course_name=course.course_name,
        syllabus_status=course.syllabus_status,
        topic_count=len(topics),
        units=[UnitOut(unit_name=name, topics=items) for name, items in units.items()],
    )


@router.post("/{course_id}/syllabus", response_model=CourseTopicsOut, status_code=status.HTTP_201_CREATED)
async def upload_syllabus(
    course_id: int,
    file: UploadFile | None = File(default=None, description="PDF, DOCX or TXT, up to 5 MB"),
    text: str | None = Form(default=None, description="Syllabus text, if no file is uploaded"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = _get_own_course(course_id, current_user, db)

    try:
        if file is not None and file.filename:
            data = await file.read(MAX_UPLOAD_BYTES + 1)
            if len(data) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "The file is larger than 5 MB")
            raw_text = extract_text(file.filename, data)
        elif text and text.strip():
            raw_text = text
        else:
            raise HTTPException(422, "Upload a file or paste the syllabus text")
        units = parse_units(raw_text)
    except SyllabusError as exc:
        raise HTTPException(422, str(exc)) from exc

    has_lessons = db.scalar(
        select(func.count(Lesson.id)).join(Topic, Topic.id == Lesson.topic_id).where(Topic.course_id == course.id)
    )
    if has_lessons:
        raise HTTPException(
            409,
            "This course already has generated lessons, so its syllabus cannot be replaced",
        )

    for old in list(course.topics):
        db.delete(old)
    db.flush()

    used: set[str] = set()
    for unit in units:
        unit_name = f"Unit {unit['unit_number']}: {unit['unit_title']}"[:150]
        for name in unit["topics"]:
            key = name.lower()
            if key in used:        # topic names are unique per course
                continue
            used.add(key)
            db.add(Topic(course_id=course.id, unit_name=unit_name, topic_name=name))

    course.syllabus_text = raw_text.strip()[:MAX_SYLLABUS_CHARS]
    course.syllabus_status = SYLLABUS_ANALYZED
    record(db, current_user.id, "Syllabus uploaded", course.course_name, f"{len(units)} units, {len(used)} topics")
    db.commit()
    db.refresh(course)
    return course_topics(db, course)


@router.get("/{course_id}/topics", response_model=CourseTopicsOut)
def list_topics(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return course_topics(db, _get_own_course(course_id, current_user, db))
