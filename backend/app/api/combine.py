"""Combine topics, or the lessons made from them, into one."""
import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.courses import _get_own_course
from app.api.syllabus import course_topics
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.classroom import LessonReference
from app.models.generation import JOB_ACTIVE, GenerationJob
from app.models.lesson import LESSON_APPROVED, LESSON_DRAFT, Lesson, LessonApproval, Topic
from app.models.user import User
from app.schemas.lesson import LessonContent
from app.schemas.syllabus import CourseTopicsOut
from app.services.lesson_content import read_content
from app.services.logbook import record

router = APIRouter(prefix="/api/teacher/courses", tags=["syllabus"],
                   dependencies=[Depends(require_roles(ROLE_TEACHER))], responses=AUTH_RESPONSES)


class CombineIn(BaseModel):
    topic_ids: list[int] = Field(min_length=2, max_length=10)
    name: str = Field(min_length=2, max_length=200)


def _together(lessons: list[Lesson]) -> LessonContent:
    parts = [read_content(lesson) for lesson in lessons]
    return LessonContent(
        explanation="\n\n".join(p.explanation for p in parts if p.explanation),
        examples=[e for p in parts for e in p.examples], activities=[a for p in parts for a in p.activities],
        quiz=[q for p in parts for q in p.quiz], objectives=[o for p in parts for o in p.objectives],
        spoken_script="\n\n".join(p.spoken_script for p in parts if p.spoken_script),
    )


@router.post("/{course_id}/topics/combine", response_model=CourseTopicsOut,
             responses={404: {"description": "Course or topic not found"},
                        409: {"description": "Published lesson, running generation, name in use, or only some topics have a lesson"}})
def combine_topics(course_id: int, payload: CombineIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The first topic stays and gets the new name; the others are removed.

    Topics without lessons: the AI later writes one lesson about all of them.
    Topics with lessons: the texts, examples, activities and quizzes are put together into one draft.
    """
    course = _get_own_course(course_id, current_user, db)
    name = " ".join(payload.name.split())
    ids = set(payload.topic_ids)
    topics = db.scalars(select(Topic).where(Topic.course_id == course.id, Topic.id.in_(ids)).order_by(Topic.id)).all()
    if len(topics) != len(ids):
        raise HTTPException(404, "Topic not found in this course")
    if len(topics) < 2 or len(name) < 2:
        raise HTTPException(422, "Choose at least two topics and give a name")
    if db.scalar(select(GenerationJob.id).where(GenerationJob.course_id == course.id, GenerationJob.status.in_(JOB_ACTIVE)).limit(1)):
        raise HTTPException(409, "The AI is writing lessons for this course now. Combine when it has finished")
    if db.scalar(select(Topic.id).where(Topic.course_id == course.id, Topic.id.not_in(ids), func.lower(Topic.topic_name) == name.lower()).limit(1)):
        raise HTTPException(409, "Another topic of this course already has this name")

    lessons = db.scalars(select(Lesson).where(Lesson.topic_id.in_(ids)).order_by(Lesson.topic_id, Lesson.id)).all()
    if lessons and {lesson.topic_id for lesson in lessons} != ids:
        raise HTTPException(409, "Some of these topics have a lesson and some do not. Choose only topics with lessons, or only topics without")
    if any(lesson.approval and lesson.approval.status == LESSON_APPROVED for lesson in lessons):
        raise HTTPException(409, "A published lesson is locked and cannot be combined")

    first, *others = topics
    goals = [line for t in topics for line in ((t.learning_objectives or "").split("\n") if t.learning_objectives
                                              else [f"Explain {t.topic_name} with a real-world example"]) if line.strip()]
    first.learning_objectives = "\n".join(goals)
    first.description = ("Combined from: " + ", ".join(t.topic_name for t in topics))[:2000]
    if lessons:
        kept, *rest = lessons
        content = _together(lessons)
        kept.lesson_title = name
        kept.lesson_content = json.dumps(content.model_dump(), ensure_ascii=False)
        kept.learning_objectives = "\n".join(content.objectives)
        if kept.approval is None:
            kept.approval = LessonApproval(teacher_id=current_user.id)
        kept.approval.status, kept.approval.feedback = LESSON_DRAFT, None
        for reference in db.scalars(select(LessonReference).where(LessonReference.lesson_id.in_([lesson.id for lesson in rest]))):
            reference.lesson_id = kept.id
        db.flush()
        for lesson in rest:
            db.delete(lesson)
    db.flush()
    for topic in others:
        db.delete(topic)
    db.flush()                      # the old names are free before the new one is set
    first.topic_name = name
    record(db, current_user.id, "Lessons combined" if lessons else "Topics combined", course.course_name, name)
    db.commit()
    db.expire_all()
    return course_topics(db, course)
