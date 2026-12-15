from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_SYLLABUS_CHARS = 100_000


class CourseCreate(BaseModel):
    course_name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    syllabus_text: str | None = Field(default=None, max_length=MAX_SYLLABUS_CHARS)

    @field_validator("course_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Course name must contain at least 2 characters")
        return v


class CourseUpdate(BaseModel):
    course_name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    syllabus_text: str | None = Field(default=None, max_length=MAX_SYLLABUS_CHARS)

    @field_validator("course_name")
    @classmethod
    def strip_name(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Course name must contain at least 2 characters")
        return v


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_name: str
    description: str | None
    syllabus_status: str
    has_syllabus: bool
    created_at: datetime
    updated_at: datetime


class SyllabusStatusOut(BaseModel):
    course_id: int
    course_name: str
    syllabus_status: str
    has_syllabus: bool
    syllabus_chars: int
