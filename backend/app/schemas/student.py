from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.classroom import ReferenceOut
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
    enrolled_count: int = 0
    coming_soon: bool = False      # no approved lesson yet
    theme: str = "indigo"          # cover of the course
    cover: str | None = None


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


class TeachingLine(BaseModel):
    """One line the virtual teacher speaks."""
    kind: str            # greet, topic, listen, teach, link, example, check or close
    source: str          # English
    text: str            # the chosen language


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
    position: int = 0             # line where the student stopped, 0 = the beginning
    content: LessonContent
    lines: list[TeachingLine]     # what the virtual teacher says, in order
    recap: list[int] = []         # numbers of the lines of the one-minute recap
    references: list[ReferenceOut] = []


class LessonPositionIn(BaseModel):
    line: int = Field(ge=0, le=10_000)


class LessonTranslationOut(BaseModel):
    """AI translation of the approved script, sentence by sentence.
    ready=false: still being prepared; message says why, and the page asks again."""
    lesson_id: int
    language: str
    ready: bool = True
    message: str = ""
    sentences: list[TeachingLine] = []


class SentenceSpeech(BaseModel):
    """Sound of one sentence and the time of each word."""
    audio: str                    # MP3, base64
    marks: list[list[int]]        # [milliseconds, position in the sentence]
