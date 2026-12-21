"""Topic, Lesson and LessonApproval models (Module 1 integration, step 1)."""
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models import Course, Lesson, LessonApproval, Topic, User
from app.models.lesson import LESSON_DRAFT


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


def make_course(db) -> tuple[User, Course]:
    teacher = User(name="Arun Kumar", email="arun@test.com", password_hash="x", role="teacher")
    db.add(teacher)
    db.flush()
    course = Course(teacher_id=teacher.id, course_name="Operating Systems")
    db.add(course)
    db.flush()
    return teacher, course


def test_course_topic_lesson_approval_chain(db):
    teacher, course = make_course(db)
    topic = Topic(course=course, unit_name="Unit 1", topic_name="Processes")
    lesson = Lesson(topic=topic, lesson_title="What is a process?", lesson_content="...", generated_by=teacher.id)
    lesson.approval = LessonApproval(teacher_id=teacher.id)
    db.add_all([topic, lesson])
    db.commit()

    saved = db.scalar(select(Lesson))
    assert saved.topic.course.course_name == "Operating Systems"
    assert saved.approval.status == LESSON_DRAFT
    assert saved.approval.approved_at is None
    assert course.topics[0].lessons[0].id == saved.id


def test_topic_name_unique_per_course(db):
    _, course = make_course(db)
    db.add_all([
        Topic(course_id=course.id, unit_name="Unit 1", topic_name="Processes"),
        Topic(course_id=course.id, unit_name="Unit 2", topic_name="Processes"),
    ])
    with pytest.raises(IntegrityError):
        db.commit()


def test_one_approval_per_lesson(db):
    teacher, course = make_course(db)
    lesson = Lesson(topic=Topic(course=course, unit_name="Unit 1", topic_name="Threads"), lesson_title="Threads")
    db.add(lesson)
    db.flush()
    db.add_all([LessonApproval(lesson_id=lesson.id, teacher_id=teacher.id),
                LessonApproval(lesson_id=lesson.id, teacher_id=teacher.id)])
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_course_removes_topics_lessons_and_approvals(db):
    teacher, course = make_course(db)
    lesson = Lesson(topic=Topic(course=course, unit_name="Unit 1", topic_name="Memory"), lesson_title="Paging")
    lesson.approval = LessonApproval(teacher_id=teacher.id)
    db.add(lesson)
    db.commit()

    db.delete(course)
    db.commit()
    assert db.scalar(select(Topic)) is None
    assert db.scalar(select(Lesson)) is None
    assert db.scalar(select(LessonApproval)) is None
