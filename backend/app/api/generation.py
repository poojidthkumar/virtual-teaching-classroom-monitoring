"""AI lesson generation and progress polling.

Module 1 integration step 3: POST /api/teacher/courses/{id}/generate starts a
background job that drafts one lesson per topic.
M2-P03: GET /api/teacher/generation-jobs/{job_id} returns live progress for
the AI Generation Progress screen (poll every 1 to 2 seconds).
"""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.courses import _get_own_course
from app.core.config import get_settings
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.generation import JOB_ACTIVE, JOB_COMPLETED, JOB_FAILED, JOB_QUEUED, GenerationJob
from app.models.lesson import Topic
from app.models.teaching_options import OwnTeachingMethod, TeachingOptions
from app.models.user import User
from app.schemas.generation import GenerateRequest, GenerationJobOut, GenerationStep, LessonOptionsIn
from app.services.lesson_generation import options_of, run_generation_job, topics_without_lessons
from app.services.llm_client import call_llm
from app.services.logbook import record

router = APIRouter(
    prefix="/api/teacher",
    tags=["lesson generation"],
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
    responses=AUTH_RESPONSES,
)


def get_llm_call():
    """The LLM function used for generation (tests replace it with a fake)."""
    if not get_settings().llm_api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI lesson generation is not configured: set LLM_API_KEY in .env",
        )
    return call_llm


def job_out(job: GenerationJob, topic_count: int) -> GenerationJobOut:
    finished = job.done_topics + job.failed_topics
    percent = 100 if job.status == JOB_COMPLETED else (int(finished * 100 / job.total_topics) if job.total_topics else 0)
    running = job.status in JOB_ACTIVE
    lessons_state = "done" if job.status == JOB_COMPLETED else "failed" if job.status == JOB_FAILED else "active"
    steps = [
        GenerationStep(key="read", label="Read syllabus", state="done"),
        GenerationStep(key="topics", label=f"Extract topics ({topic_count})", state="done"),
        GenerationStep(key="lessons", label="Write explanations, examples, activities and quizzes", state=lessons_state),
        GenerationStep(key="review", label="Ready for teacher review",
                       state="waiting" if running else ("done" if job.done_topics else "failed")),
    ]
    return GenerationJobOut(
        id=job.id, course_id=job.course_id, status=job.status,
        total_topics=job.total_topics, done_topics=job.done_topics, failed_topics=job.failed_topics,
        percent=percent, current_topic=job.current_topic, error=job.error,
        started_at=job.started_at, finished_at=job.finished_at, steps=steps,
    )


def _topic_count(db: Session, course_id: int) -> int:
    return db.scalar(select(func.count(Topic.id)).where(Topic.course_id == course_id)) or 0


def _save_options(db: Session, course_id: int, options: LessonOptionsIn) -> None:
    saved = db.scalar(select(TeachingOptions).where(TeachingOptions.course_id == course_id))
    if saved is None:
        saved = TeachingOptions(course_id=course_id)
        db.add(saved)
    for field in ("method", "quiz_questions", "quiz_level"):
        setattr(saved, field, getattr(options, field))
    if options.own_method:              # kept when another method is chosen, so it can be used again
        own = db.scalar(select(OwnTeachingMethod).where(OwnTeachingMethod.course_id == course_id))
        if own is None:
            own = OwnTeachingMethod(course_id=course_id)
            db.add(own)
        own.text = options.own_method


@router.get("/courses/{course_id}/lesson-options", response_model=LessonOptionsIn)
def lesson_options(course_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Teaching method and quiz options last used for this course."""
    return options_of(db, _get_own_course(course_id, current_user, db).id)


@router.post("/courses/{course_id}/generate", response_model=GenerationJobOut, status_code=status.HTTP_202_ACCEPTED,
             responses={409: {"description": "No topics, nothing to generate, or a job is already running"},
                        503: {"description": "LLM is not configured"}})
def start_generation(
    course_id: int,
    background: BackgroundTasks,
    payload: GenerateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm_call=Depends(get_llm_call),
):
    course = _get_own_course(course_id, current_user, db)
    if not _topic_count(db, course.id):
        raise HTTPException(409, "Upload a syllabus first: this course has no topics")
    running = db.scalar(select(GenerationJob).where(
        GenerationJob.course_id == course.id, GenerationJob.status.in_(JOB_ACTIVE)))
    if running is not None:
        raise HTTPException(409, f"Lesson generation is already running for this course (job {running.id})")
    payload = payload or GenerateRequest()
    open_ids = {t.id for t in topics_without_lessons(db, course.id)}
    if not open_ids:
        raise HTTPException(409, "Every topic in this course already has a lesson")
    chosen = open_ids if payload.topic_ids is None else open_ids & set(payload.topic_ids)
    if not chosen:
        raise HTTPException(409, "The chosen topics already have lessons")
    pending = len(chosen)
    if payload.options is not None:
        _save_options(db, course.id, payload.options)

    job = GenerationJob(course_id=course.id, teacher_id=current_user.id, status=JOB_QUEUED, total_topics=pending)
    db.add(job)
    record(db, current_user.id, "AI lessons started", course.course_name, f"{pending} topics")
    db.commit()
    db.refresh(job)
    background.add_task(run_generation_job, job.id, llm_call, topic_ids=sorted(chosen))
    return job_out(job, _topic_count(db, course.id))


def _own_job(db: Session, job_id: int, teacher: User) -> GenerationJob:
    job = db.get(GenerationJob, job_id)
    if job is None or job.teacher_id != teacher.id:
        raise HTTPException(404, "Generation job not found")
    return job


@router.get("/generation-jobs/{job_id}", response_model=GenerationJobOut)
def generation_progress(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = _own_job(db, job_id, current_user)
    return job_out(job, _topic_count(db, job.course_id))


@router.get("/courses/{course_id}/generation-jobs/latest", response_model=GenerationJobOut)
def latest_generation(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = _get_own_course(course_id, current_user, db)
    job = db.scalar(select(GenerationJob).where(GenerationJob.course_id == course.id)
                    .order_by(GenerationJob.id.desc()).limit(1))
    if job is None:
        raise HTTPException(404, "No lesson generation has been started for this course")
    return job_out(job, _topic_count(db, course.id))
