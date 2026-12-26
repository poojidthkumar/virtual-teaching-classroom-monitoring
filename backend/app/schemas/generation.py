from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.services.teaching_methods import MAX_OWN_METHOD, MAX_QUIZ, MIN_QUIZ, OWN_METHOD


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


class LessonOptionsIn(BaseModel):
    """How the AI writes the lessons of a course."""
    model_config = ConfigDict(from_attributes=True)

    method: Literal["standard", "story", "practical", "questions", "exam", "simple", "own"] = "standard"
    quiz_questions: int = Field(default=3, ge=MIN_QUIZ, le=MAX_QUIZ)
    quiz_level: Literal["mixed", "easy", "medium", "hard"] = "mixed"
    own_method: str = Field(default="", max_length=MAX_OWN_METHOD)

    @model_validator(mode="after")
    def own_method_has_text(self):
        self.own_method = self.own_method.strip()
        if self.method == OWN_METHOD and len(self.own_method) < 10:
            raise ValueError("Describe your own teaching method in at least 10 characters")
        return self


class GenerateRequest(BaseModel):
    """topic_ids: the topics the teacher ticked; without it, every topic that has no lesson."""
    topic_ids: list[int] | None = Field(default=None, min_length=1, max_length=1000)
    options: LessonOptionsIn | None = None
