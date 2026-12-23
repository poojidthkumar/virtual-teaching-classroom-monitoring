"""Read the lesson package stored as JSON in lessons.lesson_content."""
import json

from app.models.lesson import Lesson
from app.schemas.lesson import LessonContent


def read_content(lesson: Lesson) -> LessonContent:
    """Lesson content, or the plain text as the explanation if it is not valid."""
    try:
        data = json.loads(lesson.lesson_content or "{}")
    except json.JSONDecodeError:
        data = {"explanation": lesson.lesson_content or ""}
    if not isinstance(data, dict):
        data = {}
    allowed = LessonContent.model_fields.keys()
    try:
        return LessonContent(**{k: v for k, v in data.items() if k in allowed})
    except ValueError:
        return LessonContent(explanation=str(data.get("explanation", "")))
