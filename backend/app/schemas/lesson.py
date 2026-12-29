from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class QuizQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    options: list[str] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)

    @field_validator("options")
    @classmethod
    def options_not_empty(cls, v: list[str]) -> list[str]:
        v = [o.strip() for o in v]
        if any(not o for o in v):
            raise ValueError("Every quiz option needs text")
        return v


class LessonContent(BaseModel):
    """The lesson package stored in lessons.lesson_content (JSON)."""
    explanation: str = ""
    examples: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    quiz: list[QuizQuestion] = Field(default_factory=list)
    spoken_script: str = ""
    objectives: list[str] = Field(default_factory=list)


class LessonSummary(BaseModel):
    id: int
    lesson_title: str
    topic_id: int
    topic_name: str
    status: str
    updated_at: datetime


class UnitLessons(BaseModel):
    unit_name: str
    lessons: list[LessonSummary]


class CourseLessonsOut(BaseModel):
    course_id: int
    course_name: str
    counts: dict[str, int]
    units: list[UnitLessons]


class CourseTranslationsOut(BaseModel):
    """Approved lessons that are ready in Tamil and Telugu. waiting = translations still in the queue."""
    approved: int
    tamil: int
    telugu: int
    waiting: int
    message: str


class LessonOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    unit_name: str
    topic_name: str
    lesson_title: str
    status: str
    feedback: str | None
    approved_at: datetime | None
    locked: bool
    content: LessonContent
    updated_at: datetime


class LessonUpdate(BaseModel):
    lesson_title: str | None = Field(default=None, min_length=3, max_length=200)
    explanation: str | None = Field(default=None, min_length=10, max_length=5000)
    examples: list[str] | None = Field(default=None, max_length=5)
    activities: list[str] | None = Field(default=None, max_length=8)
    quiz: list[QuizQuestion] | None = Field(default=None, max_length=10)
    spoken_script: str | None = Field(default=None, max_length=8000)

    @field_validator("examples", "activities")
    @classmethod
    def drop_blank(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else [x.strip() for x in v if x and x.strip()]


class RejectRequest(BaseModel):
    feedback: str = Field(min_length=5, max_length=2000)


class LessonVideoOut(BaseModel):
    lesson_id: int
    url: str                    # holds a ticket; ask for a new one after 4 hours
    size_bytes: int
    saved_at: datetime
