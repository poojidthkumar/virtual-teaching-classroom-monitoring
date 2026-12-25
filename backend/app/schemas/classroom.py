from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.official_sites import check_official

Theme = Literal["indigo", "ocean", "forest", "sunset", "berry", "circuit", "notebook", "maths"]


class Cleaned(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class LookIn(BaseModel):
    theme: Theme


class LookOut(BaseModel):
    theme: str
    cover: str | None


class PostIn(Cleaned):
    text: str = Field(min_length=1, max_length=2000)


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    created_at: datetime


class ClassLesson(BaseModel):
    id: int
    lesson_title: str
    status: str               # a student gets approved lessons only
    completed: bool = False


class ClassUnit(BaseModel):
    unit_name: str
    lessons: list[ClassLesson]


class ClassPage(BaseModel):
    course_id: int
    course_name: str
    teacher_name: str
    theme: str
    cover: str | None
    enrolled_count: int
    students: list[str] = []      # names, for the teacher only
    posts: list[PostOut]
    units: list[ClassUnit]


class ReferenceIn(Cleaned):
    kind: Literal["image", "video", "link"]
    title: str = Field(min_length=2, max_length=150)
    url: str = Field(max_length=500)

    @field_validator("url")
    @classmethod
    def official(cls, value: str) -> str:
        return check_official(value)


class ReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    url: str


class TaskIn(Cleaned):
    title: str = Field(min_length=2, max_length=200)
    assignee: Literal["Teacher", "Virtual teacher"] = "Teacher"
    course_name: str = Field(default="", max_length=150)
    due_date: date | None = None


class TaskUpdate(BaseModel):
    done: bool


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    assignee: str
    course_name: str
    due_date: date | None
    done_at: datetime | None


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    who: str
    action: str
    course_name: str
    detail: str


class SheetState(BaseModel):
    configured: bool
    link: str
    waiting: int              # own entries not in the Google Sheet yet
    error: str


class LogbookOut(BaseModel):
    sheet: SheetState
    tasks: list[TaskOut]
    entries: list[LogOut]


class IntroLine(BaseModel):
    label: str                # branch of the mind map
    text: str                 # what the teacher says


class IntroOut(BaseModel):
    title: str
    lines: list[IntroLine]
