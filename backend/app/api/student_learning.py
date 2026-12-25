"""Student Dashboard, enrollment and approved-only lessons (M2-P04).

Students only ever receive lessons whose approval status is APPROVED, and
only for courses they are enrolled in.
"""
import base64
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.classroom import course_looks, lesson_references
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_STUDENT
from app.db.session import get_db
from app.models.course import SYLLABUS_ANALYZED, Course
from app.models.enrollment import Enrollment, LessonPosition, LessonProgress
from app.models.lesson import LESSON_APPROVED, Lesson, LessonApproval, Topic
from app.models.user import User
from app.schemas.classroom import LookOut, ReferenceOut
from app.schemas.student import (
    ContinueLearning,
    LessonPositionIn,
    LessonTranslationOut,
    SentenceSpeech,
    StudentCounts,
    StudentCourse,
    StudentCourseLessons,
    StudentDashboard,
    StudentLesson,
    StudentLessonOut,
    StudentUnit,
)
from app.services.lesson_content import read_content
from app.services.llm_client import call_llm
from app.services.logbook import VIRTUAL, record
from app.services.recap import recap_lines
from app.services.speech import SpeechUnavailable, speak, synthesize
from app.services.teaching import stored_translation, teaching_lines
from app.services.translation_queue import STUDENT, translations

router = APIRouter(
    prefix="/api/student",
    tags=["student learning"],
    dependencies=[Depends(require_roles(ROLE_STUDENT))],
    responses=AUTH_RESPONSES,
)


def approved_lessons_query():
    """Lessons a student may see: approval status APPROVED."""
    return (
        select(Lesson, Topic)
        .join(Topic, Topic.id == Lesson.topic_id)
        .join(LessonApproval, LessonApproval.lesson_id == Lesson.id)
        .where(LessonApproval.status == LESSON_APPROVED)
    )


def _approved_counts(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(Topic.course_id, func.count(Lesson.id))
        .join(Lesson, Lesson.topic_id == Topic.id)
        .join(LessonApproval, LessonApproval.lesson_id == Lesson.id)
        .where(LessonApproval.status == LESSON_APPROVED)
        .group_by(Topic.course_id)
    ).all()
    return dict(rows)


def _completed_counts(db: Session, student_id: int) -> dict[int, int]:
    rows = db.execute(
        select(Topic.course_id, func.count(LessonProgress.id))
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .join(Topic, Topic.id == Lesson.topic_id)
        .join(LessonApproval, LessonApproval.lesson_id == Lesson.id)
        .where(LessonProgress.student_id == student_id,
               LessonProgress.completed_at.is_not(None),
               LessonApproval.status == LESSON_APPROVED)
        .group_by(Topic.course_id)
    ).all()
    return dict(rows)


def _percent(done: int, total: int) -> int:
    return round(done * 100 / total) if total else 0


def _enrolled_counts(db: Session) -> dict[int, int]:
    return dict(db.execute(select(Enrollment.course_id, func.count(Enrollment.id)).group_by(Enrollment.course_id)).all())


def _course_card(course: Course, teacher: User, approved: dict, completed: dict, enrollment, enrolled: dict,
                 look: LookOut) -> StudentCourse:
    total = approved.get(course.id, 0)
    done = completed.get(course.id, 0)
    return StudentCourse(
        id=course.id, course_name=course.course_name, description=course.description,
        teacher_name=teacher.name, approved_lessons=total, completed_lessons=done,
        percent=_percent(done, total), enrolled=enrollment is not None,
        enrolled_at=enrollment.created_at if enrollment is not None else None,
        enrolled_count=enrolled.get(course.id, 0), coming_soon=total == 0,
        theme=look.theme, cover=look.cover,
    )


def _enrollment(db: Session, course_id: int, student_id: int) -> Enrollment | None:
    return db.scalar(select(Enrollment).where(Enrollment.course_id == course_id, Enrollment.student_id == student_id))


def _continue_learning(db: Session, student: User, cards: list[StudentCourse]) -> ContinueLearning | None:
    """The most recently opened unfinished lesson, else the first unfinished one."""
    enrolled_ids = [c.id for c in cards]
    if not enrolled_ids:
        return None
    done_ids = select(LessonProgress.lesson_id).where(
        LessonProgress.student_id == student.id, LessonProgress.completed_at.is_not(None))
    base = approved_lessons_query().where(Topic.course_id.in_(enrolled_ids), Lesson.id.not_in(done_ids))
    row = db.execute(
        base.join(LessonProgress, (LessonProgress.lesson_id == Lesson.id) & (LessonProgress.student_id == student.id))
        .order_by(LessonProgress.last_opened_at.desc()).limit(1)
    ).first() or db.execute(base.order_by(Topic.course_id, Topic.id, Lesson.id).limit(1)).first()
    if row is None:
        return None
    lesson, topic = row
    card = next(c for c in cards if c.id == topic.course_id)
    return ContinueLearning(course_id=card.id, course_name=card.course_name, lesson_id=lesson.id,
                            lesson_title=lesson.lesson_title, unit_name=topic.unit_name, percent=card.percent)


@router.get("/dashboard", response_model=StudentDashboard)
def student_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Course, User, Enrollment)
        .join(Enrollment, Enrollment.course_id == Course.id)
        .join(User, User.id == Course.teacher_id)
        .where(Enrollment.student_id == current_user.id)
        .order_by(Enrollment.created_at.desc(), Course.id)
    ).all()
    approved, completed = _approved_counts(db), _completed_counts(db, current_user.id)
    enrolled, looks = _enrolled_counts(db), course_looks(db, [row[0].id for row in rows])
    cards = [_course_card(c, t, approved, completed, e, enrolled, looks[c.id]) for c, t, e in rows]
    total = sum(c.approved_lessons for c in cards)
    done = sum(c.completed_lessons for c in cards)
    return StudentDashboard(
        counts=StudentCounts(enrolled_courses=len(cards), available_lessons=total,
                             completed_lessons=done, overall_percent=_percent(done, total)),
        continue_learning=_continue_learning(db, current_user, cards),
        courses=cards,
    )


@router.get("/courses/catalog", response_model=list[StudentCourse])
def course_catalog(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Courses with approved lessons (M2-K04), then those still in review as "coming soon"."""
    approved, completed = _approved_counts(db), _completed_counts(db, current_user.id)
    enrollments = {e.course_id: e for e in db.scalars(select(Enrollment).where(Enrollment.student_id == current_user.id))}
    rows = db.execute(
        select(Course, User).join(User, User.id == Course.teacher_id)
        .where(User.is_active, or_(Course.syllabus_status == SYLLABUS_ANALYZED, Course.id.in_(list(approved))))
        .order_by(Course.course_name)
    ).all()
    enrolled, looks = _enrolled_counts(db), course_looks(db, [row[0].id for row in rows])
    cards = [_course_card(c, t, approved, completed, enrollments.get(c.id), enrolled, looks[c.id]) for c, t in rows]
    return sorted(cards, key=lambda card: card.coming_soon)


@router.post("/courses/{course_id}/enroll", response_model=StudentCourse, status_code=status.HTTP_201_CREATED,
             responses={404: {"description": "Course not found"}, 409: {"description": "Already enrolled"}})
def enroll(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(404, "Course not found")
    if _enrollment(db, course_id, current_user.id):
        raise HTTPException(409, "You are already enrolled in this course")
    if not _approved_counts(db).get(course_id):
        raise HTTPException(409, "This course is coming soon. You can enroll when its first lesson is published")
    enrollment = Enrollment(course_id=course_id, student_id=current_user.id)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return _course_card(course, db.get(User, course.teacher_id), _approved_counts(db),
                        _completed_counts(db, current_user.id), enrollment, _enrolled_counts(db),
                        course_looks(db, [course.id])[course.id])


@router.delete("/courses/{course_id}/enroll", status_code=status.HTTP_204_NO_CONTENT,
               responses={404: {"description": "Not enrolled"}})
def unenroll(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enrollment = _enrollment(db, course_id, current_user.id)
    if enrollment is None:
        raise HTTPException(404, "You are not enrolled in this course")
    db.delete(enrollment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/courses/{course_id}/lessons", response_model=StudentCourseLessons,
            responses={404: {"description": "Not enrolled in this course"}})
def course_lessons(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Approved lessons only, grouped by unit, with the student's completion."""
    course = db.get(Course, course_id)
    if course is None or _enrollment(db, course_id, current_user.id) is None:
        raise HTTPException(404, "Enroll in this course to see its lessons")
    done = set(db.scalars(select(LessonProgress.lesson_id).where(
        LessonProgress.student_id == current_user.id, LessonProgress.completed_at.is_not(None))))
    units: "OrderedDict[str, list[StudentLesson]]" = OrderedDict()
    for lesson, topic in db.execute(approved_lessons_query().where(Topic.course_id == course_id)
                                    .order_by(Topic.id, Lesson.id)).all():
        units.setdefault(topic.unit_name, []).append(StudentLesson(
            id=lesson.id, lesson_title=lesson.lesson_title, topic_name=topic.topic_name, completed=lesson.id in done))
    lessons = [l for items in units.values() for l in items]
    return StudentCourseLessons(
        course_id=course.id, course_name=course.course_name,
        percent=_percent(sum(l.completed for l in lessons), len(lessons)),
        units=[StudentUnit(unit_name=n, lessons=items) for n, items in units.items()],
    )


def _available_lesson(db: Session, lesson_id: int, student_id: int) -> tuple[Lesson, Topic]:
    """An approved lesson of a course the student is enrolled in, else 404."""
    row = db.execute(approved_lessons_query().where(Lesson.id == lesson_id)).first()
    if row is None or _enrollment(db, row[1].course_id, student_id) is None:
        raise HTTPException(404, "Lesson not found")
    return row


def _progress(db: Session, lesson_id: int, student_id: int) -> LessonProgress:
    """The student's progress record for a lesson, created on first use."""
    progress = db.scalar(select(LessonProgress).where(
        LessonProgress.lesson_id == lesson_id, LessonProgress.student_id == student_id))
    if progress is None:
        progress = LessonProgress(lesson_id=lesson_id, student_id=student_id)
        db.add(progress)
    return progress


def _position(db: Session, lesson_id: int, student_id: int) -> LessonPosition | None:
    return db.scalar(select(LessonPosition).where(
        LessonPosition.lesson_id == lesson_id, LessonPosition.student_id == student_id))


@router.put("/lessons/{lesson_id}/position", status_code=status.HTTP_204_NO_CONTENT,
            responses={404: {"description": "Lesson not available"}})
def save_position(lesson_id: int, payload: LessonPositionIn, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Remember the line where the student stopped (Continue / Begin). 0 = the beginning."""
    _available_lesson(db, lesson_id, current_user.id)
    position = _position(db, lesson_id, current_user.id)
    if position is None:
        position = LessonPosition(lesson_id=lesson_id, student_id=current_user.id)
        db.add(position)
    position.line = payload.line
    try:
        db.commit()
    except IntegrityError:          # saved at the same time from another tab
        db.rollback()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/lessons/{lesson_id}", response_model=StudentLessonOut,
            responses={404: {"description": "Lesson not available"}})
def open_lesson(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Content of an approved lesson (M2-K05). Records it as the last opened lesson."""
    lesson, topic = _available_lesson(db, lesson_id, current_user.id)
    progress = _progress(db, lesson_id, current_user.id)
    progress.last_opened_at = datetime.now(timezone.utc)
    db.commit()
    course = db.get(Course, topic.course_id)
    lines = teaching_lines(lesson)
    position = _position(db, lesson_id, current_user.id)
    return StudentLessonOut(
        id=lesson.id, course_id=course.id, course_name=course.course_name,
        teacher_name=db.get(User, course.teacher_id).name, unit_name=topic.unit_name, topic_name=topic.topic_name,
        lesson_title=lesson.lesson_title, completed=progress.completed_at is not None,
        position=position.line if position else 0, content=read_content(lesson),
        lines=lines, recap=recap_lines(lines),
        references=[ReferenceOut.model_validate(r) for r in lesson_references(db, lesson.id)],
    )


def get_translation_llm():
    """The LLM function used for translation (tests replace it with a fake)."""
    return call_llm


TRANSLATION_WAIT_SECONDS = 8.0       # a request never blocks longer; the page asks again


@router.get("/lessons/{lesson_id}/translation", response_model=LessonTranslationOut,
            responses={202: {"description": "Still being prepared, ask again", "model": LessonTranslationOut},
                       404: {"description": "Lesson not available"}, 502: {"description": "The AI translation failed"},
                       503: {"description": "The AI service is not configured"}})
def lesson_translation(lesson_id: int, language: Literal["ta", "te"], response: Response,
                       current_user: User = Depends(get_current_user),
                       db: Session = Depends(get_db), llm_call=Depends(get_translation_llm)):
    """The approved script in Tamil or Telugu. Prepared when the teacher approves
    the lesson; a lesson that is not ready moves to the front of the queue."""
    lesson, _ = _available_lesson(db, lesson_id, current_user.id)
    translated = stored_translation(db, lesson, language)
    if translated is None:
        db.rollback()                                      # see what the queue writes meanwhile
        translations.submit(lesson_id, language, llm_call, STUDENT)
        translations.wait(lesson_id, language, TRANSLATION_WAIT_SECONDS)
        translated = stored_translation(db, db.get(Lesson, lesson_id), language)
    if translated is None:
        failure = translations.failure(lesson_id, language)
        if failure:
            raise HTTPException(*failure)
        response.status_code = status.HTTP_202_ACCEPTED
        return LessonTranslationOut(lesson_id=lesson_id, language=language, ready=False,
                                    message=translations.message(lesson_id, language))
    return LessonTranslationOut(lesson_id=lesson_id, language=language,
                                sentences=teaching_lines(lesson, language, translated))


def get_speech_service():
    """The function that turns text into sound (tests replace it with a fake)."""
    return synthesize


@router.get("/lessons/{lesson_id}/speech/{index}", response_model=SentenceSpeech,
            responses={404: {"description": "Lesson or sentence not available"},
                       503: {"description": "The voice service is not available"}})
def sentence_speech(lesson_id: int, index: int, language: Literal["en", "ta", "te"] = "en",
                    voice: Literal["male", "female"] = "male", current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db), synth=Depends(get_speech_service)):
    """One line of the lesson, spoken by the teacher's voice in the chosen language."""
    lesson, _ = _available_lesson(db, lesson_id, current_user.id)
    if language == "en":
        lines = teaching_lines(lesson)
    else:
        translated = stored_translation(db, lesson, language)
        lines = teaching_lines(lesson, language, translated) if translated else []
    if not 0 <= index < len(lines):
        raise HTTPException(404, "Sentence not found")
    try:
        audio, marks = speak(lines[index]["text"], language, voice, synth)
    except SpeechUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    return SentenceSpeech(audio=base64.b64encode(audio).decode(), marks=marks)


@router.post("/lessons/{lesson_id}/complete", status_code=status.HTTP_204_NO_CONTENT,
             responses={404: {"description": "Lesson not available"}})
def complete_lesson(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Mark an approved lesson of an enrolled course as completed (idempotent)."""
    lesson, topic = _available_lesson(db, lesson_id, current_user.id)
    progress = _progress(db, lesson_id, current_user.id)
    if progress.completed_at is None:         # the virtual teacher has taught this lesson; no student name in the logbook
        course = db.get(Course, topic.course_id)
        record(db, course.teacher_id, "Class taught to a student", course.course_name, lesson.lesson_title, who=VIRTUAL)
    now = datetime.now(timezone.utc)
    progress.last_opened_at = progress.last_opened_at or now
    progress.completed_at = progress.completed_at or now
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
