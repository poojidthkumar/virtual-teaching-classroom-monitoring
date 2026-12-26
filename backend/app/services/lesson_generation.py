"""Generate draft lessons for a course's topics (Module 1 integration, step 3).

Uses Girishnath's lesson services (M1-G03 to M1-G07): lesson plan, activities
and quiz, and the spoken script. Runs as a background job and records its
progress in generation_jobs (polled by M2-P03).
"""
import json
import logging
import time
from datetime import datetime, timezone

from sqlalchemy import select, update

from app.db.session import SessionLocal
from app.models.course import Course
from app.models.generation import JOB_ACTIVE, JOB_COMPLETED, JOB_FAILED, JOB_RUNNING, GenerationJob
from app.models.lesson import LESSON_DRAFT, Lesson, LessonApproval, Topic
from app.models.teaching_options import OwnTeachingMethod, TeachingOptions
from app.services.activities_quiz import generate_lesson_package
from app.services.llm_client import LLMAuthError, LLMBusyError, minutes
from app.services.spoken_script import build_classroom_script
from app.services.teaching_methods import OWN_METHOD, LessonOptions

logger = logging.getLogger("app.generation")
ATTEMPTS_PER_TOPIC = 2
MAX_WAIT_FOR_LIMIT = 12 * 3600.0      # a big course may need more than one day limit
LOOK_AGAIN_SECONDS = 300.0


def _now() -> datetime:
    return datetime.now(timezone.utc)


def topics_without_lessons(db, course_id: int) -> list[Topic]:
    has_lesson = select(Lesson.topic_id)
    return list(db.scalars(
        select(Topic).where(Topic.course_id == course_id, Topic.id.not_in(has_lesson)).order_by(Topic.id)
    ))


def options_of(db, course_id: int) -> LessonOptions:
    """What the teacher chose for the course, or the standard options."""
    saved = db.scalar(select(TeachingOptions).where(TeachingOptions.course_id == course_id))
    own = db.scalar(select(OwnTeachingMethod.text).where(OwnTeachingMethod.course_id == course_id)) or ""
    if saved is None:
        return LessonOptions(own_method=own)
    method = "standard" if saved.method == OWN_METHOD and not own else saved.method
    return LessonOptions(method, saved.quiz_questions, saved.quiz_level, own)


def generate_topic_package(llm_call, course_name: str, topic: Topic, options: LessonOptions = LessonOptions()) -> dict:
    objectives = [o.strip() for o in (topic.learning_objectives or "").split("\n") if o.strip()]
    if not objectives:
        objectives = [f"Explain {topic.topic_name} with a real-world example"]
    last_error: Exception | None = None
    for _ in range(ATTEMPTS_PER_TOPIC):
        try:
            package = generate_lesson_package(llm_call, course_name, topic.unit_name, topic.topic_name, objectives, options)
            package["spoken_script"] = build_classroom_script(options.with_method(llm_call), package)
            package["objectives"] = objectives
            return package
        except (LLMAuthError, LLMBusyError):
            raise                       # retrying at once cannot help
        except (ValueError, RuntimeError) as exc:
            last_error = exc
    raise last_error  # type: ignore[misc]


def _package_when_free(db, job: GenerationJob, llm_call, course_name: str, topic: Topic, options: LessonOptions, sleep) -> dict:
    """The lesson package. When the AI limit is reached, wait and go on instead of failing the topic."""
    waited = 0.0
    while True:
        try:
            return generate_topic_package(llm_call, course_name, topic, options)
        except LLMBusyError as exc:
            if waited >= MAX_WAIT_FOR_LIMIT:
                raise
            pause = min(exc.wait, LOOK_AGAIN_SECONDS)
            waited += pause
            note = f" (AI limit reached, goes on in about {minutes(exc.wait)})"
            job.current_topic = topic.topic_name[:200 - len(note)] + note
            db.commit()
            sleep(pause)
            job.current_topic = topic.topic_name[:200]
            db.commit()


def run_generation_job(job_id: int, llm_call, sleep=time.sleep, topic_ids: list[int] | None = None) -> None:
    """Background task: generate one draft lesson per topic that has none.
    topic_ids: only these topics, when the teacher did not choose all."""
    with SessionLocal() as db:
        job = db.get(GenerationJob, job_id)
        if job is None:
            return
        course = db.get(Course, job.course_id)
        topics = topics_without_lessons(db, job.course_id)
        if topic_ids is not None:
            topics = [t for t in topics if t.id in topic_ids]
        options = options_of(db, job.course_id)
        job.status = JOB_RUNNING
        job.started_at = _now()
        job.total_topics = len(topics)
        db.commit()

        for topic in topics:
            job.current_topic = topic.topic_name[:200]
            db.commit()
            try:
                package = _package_when_free(db, job, llm_call, course.course_name, topic, options, sleep)
            except LLMAuthError as exc:   # a rejected key fails every topic: stop now
                job.failed_topics = len(topics) - job.done_topics
                job.error = str(exc)
                db.commit()
                break
            except Exception as exc:  # one bad topic must not stop the job
                logger.warning("Lesson generation failed for topic %s: %s", topic.id, exc)
                job.failed_topics += 1
                job.error = f"{topic.topic_name}: {exc}"[:2000]
                db.commit()
                continue
            lesson = Lesson(
                topic_id=topic.id,
                lesson_title=str(package.get("title") or topic.topic_name)[:200],
                lesson_content=json.dumps(package, ensure_ascii=False),
                learning_objectives="\n".join(package["objectives"]),
                generated_by=job.teacher_id,
            )
            lesson.approval = LessonApproval(teacher_id=job.teacher_id, status=LESSON_DRAFT)
            db.add(lesson)
            job.done_topics += 1
            db.commit()

        job.current_topic = None
        job.finished_at = _now()
        job.status = JOB_FAILED if job.total_topics and job.done_topics == 0 else JOB_COMPLETED
        db.commit()
        logger.info("Generation job %s finished: %s/%s lessons, %s failed",
                    job.id, job.done_topics, job.total_topics, job.failed_topics)


def fail_interrupted_jobs() -> int:
    """At startup: jobs left running by a stopped server can never finish."""
    with SessionLocal() as db:
        result = db.execute(
            update(GenerationJob)
            .where(GenerationJob.status.in_(JOB_ACTIVE))
            .values(status=JOB_FAILED, error="The server restarted before the job finished", finished_at=_now())
        )
        db.commit()
        return result.rowcount or 0
