"""Course CRUD for teachers (M1-P06).

Every route is teacher-only (router-level guard), and a teacher can only
see and change the courses they own.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.course import SYLLABUS_PENDING, SYLLABUS_UPLOADED, Course
from app.models.user import User
from app.models.classroom import CourseLook
from app.schemas.course import CourseCreate, CourseOut, CourseUpdate, SyllabusStatusOut
from app.services.covers import remove_cover
from app.services.logbook import record
from app.services.videos import VideoInUse, remove_video, video_path

logger = logging.getLogger("app.courses")

router = APIRouter(
    prefix="/api/teacher/courses",
    tags=["courses"],
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
    responses={**AUTH_RESPONSES, 404: {"description": "Course not found"}},
)


def _to_out(course: Course) -> CourseOut:
    return CourseOut(
        id=course.id,
        course_name=course.course_name,
        description=course.description,
        syllabus_status=course.syllabus_status,
        has_syllabus=bool(course.syllabus_text),
        created_at=course.created_at,
        updated_at=course.updated_at,
    )


def _get_own_course(course_id: int, teacher: User, db: Session) -> Course:
    """Return the course if it belongs to this teacher, otherwise 404.

    404 (not 403) is used so that teachers cannot discover other teachers' course ids.
    """
    course = db.get(Course, course_id)
    if course is None or course.teacher_id != teacher.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course


def _ensure_unique_name(db: Session, teacher_id: int, name: str, exclude_id: int | None = None) -> None:
    query = select(Course).where(Course.teacher_id == teacher_id, Course.course_name == name)
    existing = db.scalar(query)
    if existing is not None and existing.id != exclude_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a course with this name",
        )


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    teacher: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_unique_name(db, teacher.id, payload.course_name)
    syllabus = (payload.syllabus_text or "").strip() or None
    course = Course(
        teacher_id=teacher.id,
        course_name=payload.course_name,
        description=payload.description,
        syllabus_text=syllabus,
        syllabus_status=SYLLABUS_UPLOADED if syllabus else SYLLABUS_PENDING,
    )
    db.add(course)
    record(db, teacher.id, "Course created", payload.course_name)
    db.commit()
    db.refresh(course)
    return _to_out(course)


@router.get("", response_model=list[CourseOut])
def list_courses(teacher: User = Depends(get_current_user), db: Session = Depends(get_db)):
    courses = db.scalars(
        select(Course).where(Course.teacher_id == teacher.id).order_by(Course.created_at.desc(), Course.id.desc())
    ).all()
    return [_to_out(c) for c in courses]


@router.get("/{course_id}", response_model=CourseOut)
def get_course(course_id: int, teacher: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_out(_get_own_course(course_id, teacher, db))


@router.patch("/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    teacher: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = _get_own_course(course_id, teacher, db)
    changes = payload.model_dump(exclude_unset=True)
    if "course_name" in changes and changes["course_name"] is not None:
        _ensure_unique_name(db, teacher.id, changes["course_name"], exclude_id=course.id)
        course.course_name = changes["course_name"]
    if "description" in changes:
        course.description = changes["description"]
    if "syllabus_text" in changes:
        # A new or removed syllabus resets the analysis status.
        syllabus = (changes["syllabus_text"] or "").strip() or None
        course.syllabus_text = syllabus
        course.syllabus_status = SYLLABUS_UPLOADED if syllabus else SYLLABUS_PENDING
    db.commit()
    db.refresh(course)
    return _to_out(course)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int, teacher: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = _get_own_course(course_id, teacher, db)
    cover = db.scalar(select(CourseLook.cover_file).where(CourseLook.course_id == course.id))
    videos = [video_path(lesson) for topic in course.topics for lesson in topic.lessons]
    record(db, teacher.id, "Course removed", course.course_name)
    db.delete(course)
    db.commit()
    remove_cover(cover)
    for video in videos:
        try:
            remove_video(video)
        except VideoInUse:
            logger.warning("The video %s is being played and stays on the disk", video.name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{course_id}/syllabus-status", response_model=SyllabusStatusOut)
def syllabus_status(course_id: int, teacher: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = _get_own_course(course_id, teacher, db)
    return SyllabusStatusOut(
        course_id=course.id,
        course_name=course.course_name,
        syllabus_status=course.syllabus_status,
        has_syllabus=bool(course.syllabus_text),
        syllabus_chars=len(course.syllabus_text or ""),
    )
