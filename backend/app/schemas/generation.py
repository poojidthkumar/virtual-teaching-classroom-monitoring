from datetime import datetime

from pydantic import BaseModel


class GenerationStep(BaseModel):
    key: str
    label: str
    state: str          # done | active | waiting | failed


class GenerationJobOut(BaseModel):
    id: int
    course_id: int
    status: str         # queued | running | completed | failed
    total_topics: int
    done_topics: int
    failed_topics: int
    percent: int
    current_topic: str | None
    error: str | None
    started_at: datetime | None
    finished_at: datetime | None
    steps: list[GenerationStep]
