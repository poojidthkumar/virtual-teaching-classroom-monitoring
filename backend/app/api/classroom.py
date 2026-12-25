"""Class page: cover, announcements, lessons and people (review corrections, part 2)."""
from collections import OrderedDict

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.courses import _get_own_course
from app.api.lesson_review import _own_lesson
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_STUDENT, ROLE_TEACHER
from app.db.session import get_db
from app.models.classroom import CourseLook, CoursePost, LessonReference
from app.models.course import Course
from app.models.enrollment import Enrollment, LessonProgress
from app.models.lesson import LESSON_APPROVED, LESSON_DRAFT, Lesson, Topic
from app.models.user import User
from app.schemas.classroom import (
    ClassLesson,
    ClassPage,
    ClassUnit,
    LookIn,
    LookOut,
    PostIn,
    PostOut,
    ReferenceIn,
    ReferenceOut,
)
from app.services.covers import MAX_COVER_BYTES, cover_url, picture_type, remove_cover, save_cover
from app.services.logbook import record

router = APIRouter(prefix="/api/classes", tags=["class page"],
                   dependencies=[Depends(require_roles(ROLE_TEACHER, ROLE_STUDENT))], responses=AUTH_RESPONSES)
teacher_router = APIRouter(prefix="/api/teacher", tags=["class page"],
                           dependencies=[Depends(require_roles(ROLE_TEACHER))], responses=AUTH_RESPONSES)
MAX_REFERENCES = 10


def _look(db: Session, course_id: int) -> CourseLook | None:
    return db.scalar(select(CourseLook).where(CourseLook.course_id == course_id))


def _look_out(look: CourseLook | None) -> LookOut:
    return LookOut(theme=look.theme if look else "indigo", cover=cover_url(look.cover_file) if look else None)


def course_looks(db: Session, course_ids: list[int]) -> dict[int, LookOut]:
    looks = {look.course_id: look for look in db.scalars(select(CourseLook).where(CourseLook.course_id.in_(course_ids)))}
    return {course_id: _look_out(looks.get(course_id)) for course_id in course_ids}


@router.get("/{course_id}", response_model=ClassPage, responses={404: {"description": "Not your class"}})
def class_page(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """For the teacher of the course and for its enrolled students."""
    course = db.get(Course, course_id)
    own = course is not None and course.teacher_id == current_user.id
    enrolled = db.scalar(select(Enrollment.id).where(
        Enrollment.course_id == course_id, Enrollment.student_id == current_user.id))
    if course is None or not (own or enrolled):
        raise HTTPException(404, "Class not found")
    done = set(db.scalars(select(LessonProgress.lesson_id).where(
        LessonProgress.student_id == current_user.id, LessonProgress.completed_at.is_not(None))))
    units: "OrderedDict[str, list[ClassLesson]]" = OrderedDict()
    for lesson, topic in db.execute(select(Lesson, Topic).join(Topic, Topic.id == Lesson.topic_id)
                                    .where(Topic.course_id == course_id).order_by(Topic.id, Lesson.id)):
        status = lesson.approval.status if lesson.approval else LESSON_DRAFT
        if own or status == LESSON_APPROVED:
            units.setdefault(topic.unit_name, []).append(ClassLesson(
                id=lesson.id, lesson_title=lesson.lesson_title, status=status, completed=lesson.id in done))
    names = db.scalars(select(User.name).join(Enrollment, Enrollment.student_id == User.id)
                       .where(Enrollment.course_id == course_id).order_by(User.name)).all()
    posts = db.scalars(select(CoursePost).where(CoursePost.course_id == course_id)
                       .order_by(CoursePost.id.desc()).limit(50)).all()
    look = _look_out(_look(db, course_id))
    return ClassPage(
        course_id=course.id, course_name=course.course_name, teacher_name=db.get(User, course.teacher_id).name,
        theme=look.theme, cover=look.cover, enrolled_count=len(names), students=list(names) if own else [],
        posts=[PostOut.model_validate(p) for p in posts],
        units=[ClassUnit(unit_name=n, lessons=items) for n, items in units.items()])


def _change_look(db: Session, course_id: int, **changes) -> LookOut:
    look = _look(db, course_id)
    if look is None:
        look = CourseLook(course_id=course_id, theme="indigo")
        db.add(look)
    old = look.cover_file
    for field, value in changes.items():
        setattr(look, field, value)
    try:
        db.commit()
    except IntegrityError as exc:             # changed at the same time in another tab
        db.rollback()
        remove_cover(changes.get("cover_file"))
        raise HTTPException(409, "The cover was changed at the same time. Please try again") from exc
    if old != look.cover_file:
        remove_cover(old)
    return _look_out(look)


@teacher_router.put("/courses/{course_id}/look", response_model=LookOut)
def choose_template(course_id: int, payload: LookIn, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """Use a template as the cover. An uploaded picture is removed."""
    return _change_look(db, _get_own_course(course_id, current_user, db).id, theme=payload.theme, cover_file=None)


@teacher_router.post("/courses/{course_id}/cover", response_model=LookOut,
                     responses={413: {"description": "Larger than 3 MB"}, 422: {"description": "Not a JPG, PNG or WebP picture"}})
async def upload_cover(course_id: int, file: UploadFile = File(description="JPG, PNG or WebP, up to 3 MB"),
                       current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = _get_own_course(course_id, current_user, db)
    data = await file.read(MAX_COVER_BYTES + 1)
    if len(data) > MAX_COVER_BYTES:
        raise HTTPException(413, "The picture is larger than 3 MB")
    kind = picture_type(data)
    if kind is None:
        raise HTTPException(422, "Choose a JPG, PNG or WebP picture")
    return _change_look(db, course.id, cover_file=save_cover(data, kind))


@teacher_router.post("/courses/{course_id}/posts", response_model=PostOut, status_code=201)
def add_post(course_id: int, payload: PostIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = _get_own_course(course_id, current_user, db)
    post = CoursePost(course_id=course.id, text=payload.text)
    db.add(post)
    record(db, current_user.id, "Announcement posted", course.course_name, payload.text)
    db.commit()
    db.refresh(post)
    return post


@teacher_router.delete("/posts/{post_id}", status_code=204, responses={404: {"description": "Not found"}})
def remove_post(post_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.get(CoursePost, post_id)
    if post is None or db.get(Course, post.course_id).teacher_id != current_user.id:
        raise HTTPException(404, "Announcement not found")
    db.delete(post)
    db.commit()
    return Response(status_code=204)


def lesson_references(db: Session, lesson_id: int) -> list[LessonReference]:
    return list(db.scalars(select(LessonReference).where(LessonReference.lesson_id == lesson_id).order_by(LessonReference.id)))


@teacher_router.get("/lessons/{lesson_id}/references", response_model=list[ReferenceOut])
def references(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return lesson_references(db, _own_lesson(db, lesson_id, current_user).id)


@teacher_router.post("/lessons/{lesson_id}/references", response_model=ReferenceOut, status_code=201,
                     responses={409: {"description": "Too many references"}})
def add_reference(lesson_id: int, payload: ReferenceIn, current_user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Allowed after publishing too: a reference does not change the approved text."""
    lesson = _own_lesson(db, lesson_id, current_user)
    if db.scalar(select(func.count(LessonReference.id)).where(LessonReference.lesson_id == lesson.id)) >= MAX_REFERENCES:
        raise HTTPException(409, f"A lesson can have up to {MAX_REFERENCES} references")
    reference = LessonReference(lesson_id=lesson.id, **payload.model_dump())
    db.add(reference)
    db.commit()
    db.refresh(reference)
    return reference


@teacher_router.delete("/references/{reference_id}", status_code=204, responses={404: {"description": "Not found"}})
def remove_reference(reference_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reference = db.get(LessonReference, reference_id)
    if reference is None:
        raise HTTPException(404, "Reference not found")
    _own_lesson(db, reference.lesson_id, current_user)
    db.delete(reference)
    db.commit()
    return Response(status_code=204)
