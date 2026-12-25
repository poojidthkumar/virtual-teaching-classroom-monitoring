"""Teacher lesson review, edit and approval.

Module 1 integration step 4 (Nandha's M1-N06/M1-N07 rules in the shared
backend) and M2-P05 (fetch and update unit-wise lesson content):
- lessons are editable while draft or rejected; editing a rejected lesson
  makes it a draft again
- approving publishes the lesson to students and locks it
- rejecting needs feedback; regenerating rebuilds the content with the AI
"""
import json
from collections import OrderedDict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.courses import _get_own_course
from app.api.generation import get_llm_call
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.course import Course
from app.models.lesson import (
    LESSON_APPROVED,
    LESSON_DRAFT,
    LESSON_REJECTED,
    LESSON_STATUSES,
    Lesson,
    LessonApproval,
    Topic,
)
from app.models.user import User
from app.schemas.lesson import (
    CourseLessonsOut,
    CourseTranslationsOut,
    LessonContent,
    LessonOut,
    LessonSummary,
    LessonUpdate,
    RejectRequest,
    UnitLessons,
)
from app.services.lesson_content import read_content
from app.services.lesson_generation import generate_topic_package, options_of
from app.services.llm_client import call_llm
from app.services.logbook import record
from app.services.teaching import stored_translation
from app.services.translation import LANGUAGES
from app.services.translation_queue import approved_lessons, queue_translations, translations

router = APIRouter(
    prefix="/api/teacher",
    tags=["lesson review"],
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
    responses={**AUTH_RESPONSES, 404: {"description": "Course or lesson not found"}},
)

LOCKED_MESSAGE = "This lesson is approved and locked. Approved lessons cannot be changed"


def _status(lesson: Lesson) -> str:
    return lesson.approval.status if lesson.approval else LESSON_DRAFT


def _own_lesson(db: Session, lesson_id: int, teacher: User) -> Lesson:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None or lesson.topic.course.teacher_id != teacher.id:
        raise HTTPException(404, "Lesson not found")
    if lesson.approval is None:  # lessons created outside the generator
        lesson.approval = LessonApproval(teacher_id=teacher.id, status=LESSON_DRAFT)
        db.flush()
    return lesson


def _out(lesson: Lesson) -> LessonOut:
    topic: Topic = lesson.topic
    course: Course = topic.course
    status = _status(lesson)
    return LessonOut(
        id=lesson.id, course_id=course.id, course_name=course.course_name,
        unit_name=topic.unit_name, topic_name=topic.topic_name,
        lesson_title=lesson.lesson_title, status=status,
        feedback=lesson.approval.feedback if lesson.approval else None,
        approved_at=lesson.approval.approved_at if lesson.approval else None,
        locked=status == LESSON_APPROVED, content=read_content(lesson), updated_at=lesson.updated_at,
    )


def _ensure_editable(lesson: Lesson) -> None:
    if _status(lesson) == LESSON_APPROVED:
        raise HTTPException(409, LOCKED_MESSAGE)


@router.get("/courses/{course_id}/lessons", response_model=CourseLessonsOut)
def course_lessons(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Lessons of a course grouped by unit, for the review sidebar."""
    course = _get_own_course(course_id, current_user, db)
    rows = db.execute(
        select(Lesson, Topic)
        .join(Topic, Topic.id == Lesson.topic_id)
        .where(Topic.course_id == course.id)
        .order_by(Topic.id, Lesson.id)
    ).all()
    units: "OrderedDict[str, list[LessonSummary]]" = OrderedDict()
    counts = {s: 0 for s in LESSON_STATUSES}
    for lesson, topic in rows:
        status = _status(lesson)
        counts[status] = counts.get(status, 0) + 1
        units.setdefault(topic.unit_name, []).append(LessonSummary(
            id=lesson.id, lesson_title=lesson.lesson_title, topic_id=topic.id,
            topic_name=topic.topic_name, status=status, updated_at=lesson.updated_at,
        ))
    counts["total"] = len(rows)
    return CourseLessonsOut(
        course_id=course.id, course_name=course.course_name, counts=counts,
        units=[UnitLessons(unit_name=n, lessons=items) for n, items in units.items()],
    )


@router.get("/courses/{course_id}/translations", response_model=CourseTranslationsOut)
def course_translations(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """How many approved lessons are ready in Tamil and Telugu."""
    course = _get_own_course(course_id, current_user, db)
    lessons = approved_lessons(db, course.id)
    ready = {language: sum(stored_translation(db, lesson, language) is not None for lesson in lessons) for language in LANGUAGES}
    return CourseTranslationsOut(
        approved=len(lessons), tamil=ready["ta"], telugu=ready["te"],
        waiting=translations.waiting({lesson.id for lesson in lessons}), message=translations.message())


@router.get("/lessons/{lesson_id}", response_model=LessonOut)
def get_lesson(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(_own_lesson(db, lesson_id, current_user))


@router.patch("/lessons/{lesson_id}", response_model=LessonOut, responses={409: {"description": "Lesson is locked"}})
def update_lesson(
    lesson_id: int,
    payload: LessonUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lesson = _own_lesson(db, lesson_id, current_user)
    _ensure_editable(lesson)
    changes = payload.model_dump(exclude_unset=True)
    if "lesson_title" in changes:
        lesson.lesson_title = changes.pop("lesson_title").strip()
    if changes:
        content = read_content(lesson).model_dump()
        content.update(changes)
        lesson.lesson_content = json.dumps(LessonContent(**content).model_dump(), ensure_ascii=False)
    lesson.approval.status = LESSON_DRAFT     # an edited rejected lesson goes back to draft
    lesson.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(lesson)
    return _out(lesson)


@router.post("/lessons/{lesson_id}/approve", response_model=LessonOut, responses={409: {"description": "Already approved"}})
def approve_lesson(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lesson = _own_lesson(db, lesson_id, current_user)
    if _status(lesson) == LESSON_APPROVED:
        raise HTTPException(409, "This lesson is already approved")
    if not read_content(lesson).explanation.strip():
        raise HTTPException(422, "Add an explanation before approving the lesson")
    lesson.approval.status = LESSON_APPROVED
    lesson.approval.teacher_id = current_user.id
    lesson.approval.feedback = None
    lesson.approval.approved_at = datetime.now(timezone.utc)
    record(db, current_user.id, "Lesson published", lesson.topic.course.course_name, lesson.lesson_title)
    db.commit()
    db.refresh(lesson)
    queue_translations(lesson.id, call_llm)      # Tamil and Telugu, in the background
    return _out(lesson)


@router.post("/lessons/{lesson_id}/reject", response_model=LessonOut, responses={409: {"description": "Lesson is locked"}})
def reject_lesson(
    lesson_id: int,
    payload: RejectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lesson = _own_lesson(db, lesson_id, current_user)
    _ensure_editable(lesson)
    lesson.approval.status = LESSON_REJECTED
    lesson.approval.teacher_id = current_user.id
    lesson.approval.feedback = payload.feedback.strip()
    record(db, current_user.id, "Lesson rejected", lesson.topic.course.course_name, f"{lesson.lesson_title}: {payload.feedback.strip()}")
    db.commit()
    db.refresh(lesson)
    return _out(lesson)


@router.post("/lessons/{lesson_id}/regenerate", response_model=LessonOut,
             responses={409: {"description": "Lesson is locked"}, 502: {"description": "AI generation failed"},
                        503: {"description": "LLM is not configured"}})
def regenerate_lesson(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm_call=Depends(get_llm_call),
):
    """Rebuild this lesson's content with the AI (Regenerate button)."""
    lesson = _own_lesson(db, lesson_id, current_user)
    _ensure_editable(lesson)
    try:
        package = generate_topic_package(llm_call, lesson.topic.course.course_name, lesson.topic,
                                         options_of(db, lesson.topic.course_id))
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(502, f"The AI could not regenerate this lesson: {exc}") from exc
    lesson.lesson_title = str(package.get("title") or lesson.lesson_title)[:200]
    lesson.lesson_content = json.dumps(package, ensure_ascii=False)
    lesson.approval.status = LESSON_DRAFT
    lesson.approval.feedback = None
    lesson.updated_at = datetime.now(timezone.utc)
    record(db, current_user.id, "Lesson regenerated", lesson.topic.course.course_name, lesson.lesson_title)
    db.commit()
    db.refresh(lesson)
    return _out(lesson)


@router.delete("/lessons/{lesson_id}", status_code=204, responses={409: {"description": "Lesson is locked"}})
def remove_lesson(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove a lesson that is not published. Its topic stays, so a new lesson can be generated."""
    lesson = _own_lesson(db, lesson_id, current_user)
    _ensure_editable(lesson)
    record(db, current_user.id, "Lesson removed", lesson.topic.course.course_name, lesson.lesson_title)
    db.delete(lesson)
    db.commit()
