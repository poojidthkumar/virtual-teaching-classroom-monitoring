from datetime import datetime

from pydantic import BaseModel

from app.schemas.lesson import LessonContent


class StudentCourse(BaseModel):
    id: int
    course_name: str
    description: str | None
    teacher_name: str
    approved_lessons: int
    completed_lessons: int
    percent: int
    enrolled: bool
    enrolled_at: datetime | None = None


class ContinueLearning(BaseModel):
    course_id: int
    course_name: str
    lesson_id: int
    lesson_title: str
    unit_name: str
    percent: int


class StudentCounts(BaseModel):
    enrolled_courses: int
    available_lessons: int
    completed_lessons: int
    overall_percent: int


class StudentDashboard(BaseModel):
    counts: StudentCounts
    continue_learning: ContinueLearning | None
    courses: list[StudentCourse]


class StudentLesson(BaseModel):
    id: int
    lesson_title: str
    topic_name: str
    completed: bool


class StudentUnit(BaseModel):
    unit_name: str
    lessons: list[StudentLesson]


class StudentCourseLessons(BaseModel):
    course_id: int
    course_name: str
    percent: int
    units: list[StudentUnit]


class StudentLessonOut(BaseModel):
    """One approved lesson, opened in the Student Lesson View."""
    id: int
    course_id: int
    course_name: str
    teacher_name: str
    unit_name: str
    topic_name: str
    lesson_title: str
    completed: bool
    content: LessonContent


class TranslatedSentence(BaseModel):
    source: str
    text: str


class LessonTranslationOut(BaseModel):
    """AI translation of the approved script, sentence by sentence."""
    lesson_id: int
    language: str
    sentences: list[TranslatedSentence]
