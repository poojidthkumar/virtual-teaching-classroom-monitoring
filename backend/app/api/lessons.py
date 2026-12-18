"""
Teacher-only lesson routes (audit item #4).
POST /api/teacher/lessons/regenerate rebuilds the lesson plan for ONE topic.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.deps import AUTH_RESPONSES, require_roles
from app.core.roles import ROLE_TEACHER
from app.services.llm_client import call_llm
from app.services.regenerate import regenerate_topic

router = APIRouter(
    prefix="/api/teacher/lessons",
    tags=["lessons"],
    responses=AUTH_RESPONSES,
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
)


class RegenerateRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=150)
    objectives: list[str] = Field(default_factory=list)
    previous_explanation: str | None = Field(default=None, max_length=3000)


@router.post("/regenerate")
def regenerate_lesson_topic(payload: RegenerateRequest):
    previous = {"explanation": payload.previous_explanation} if payload.previous_explanation else None
    try:
        return regenerate_topic(call_llm, payload.topic, payload.objectives, previous)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))