from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

EventType = Literal["hand_raise", "speaking", "mobile_phone"]       # shared/event-schema.json


class SessionStart(BaseModel):
    course_id: int
    lesson_id: int | None = None
    source: Literal["camera", "demo"] = "camera"


class SessionUpdate(BaseModel):
    students: int | None = Field(default=None, ge=0, le=500)
    ended: bool = False


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int | None
    course_name: str
    lesson_title: str
    source: str
    started_at: datetime
    ended_at: datetime | None
    students: int | None


class EventIn(BaseModel):
    """shared/event-schema.json"""
    session_id: int
    event_type: EventType
    event_time: AwareDatetime
    confidence: float = Field(ge=0, le=1)
    details: str | None = Field(default=None, max_length=255)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    event_time: datetime
    confidence: float
    details: str | None


class LiveEvents(BaseModel):
    session: SessionOut | None        # None = no class is running
    events: list[EventOut]


class ReportSession(BaseModel):
    id: str
    course: str
    lesson: str
    source: str
    started_at: datetime
    ended_at: datetime | None
    students: int | None
    events: dict[EventType, int]


class ReportDoubt(BaseModel):
    id: str
    session_id: str | None      # None: asked while no class was monitored
    course: str
    topic: str
    question: str
    answer: str | None
    asked_at: datetime


class ReportsOut(BaseModel):
    sessions: list[ReportSession]
    doubts: list[ReportDoubt]
