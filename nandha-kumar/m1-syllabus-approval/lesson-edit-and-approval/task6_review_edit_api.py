import json
import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="NEXUS Teacher Lesson Review & Inline Edit API", version="1.0")

# Draft lessons சேமிக்கப்படும் ஃபோல்டர்
LESSONS_DIR = os.path.join(os.path.dirname(__file__), "lessons_data")
os.makedirs(LESSONS_DIR, exist_ok=True)


# --- Pydantic Models ---
class TopicLesson(BaseModel):
    topic_name: str
    explanation: str
    example: Optional[str] = ""
    key_points: List[str] = []


class DraftLessonCreate(BaseModel):
    syllabus_id: str
    subject_name: str
    unit_number: int
    unit_title: str
    topics: List[TopicLesson]


class InlineEditRequest(BaseModel):
    unit_title: Optional[str] = None
    topics: Optional[List[TopicLesson]] = None
    teacher_notes: Optional[str] = None


# --- Helper Functions ---
def get_lesson_file_path(lesson_id: str) -> str:
    return os.path.join(LESSONS_DIR, f"{lesson_id}.json")


def load_lesson(lesson_id: str) -> dict:
    file_path = get_lesson_file_path(lesson_id)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Lesson '{lesson_id}' not found.")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_lesson(lesson_id: str, data: dict) -> None:
    file_path = get_lesson_file_path(lesson_id)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# --- API Endpoints ---

@app.post("/api/lessons/draft", summary="Create AI-Generated Lesson in Draft State")
def create_draft_lesson(payload: DraftLessonCreate):
    lesson_id = f"LES-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now().isoformat()

    lesson_data = {
        "lesson_id": lesson_id,
        "syllabus_id": payload.syllabus_id,
        "subject_name": payload.subject_name,
        "unit_number": payload.unit_number,
        "unit_title": payload.unit_title,
        "status": "DRAFT",  # Initial state is always DRAFT
        "teacher_notes": "",
        "topics": [topic.model_dump() for topic in payload.topics],
        "created_at": now,
        "updated_at": now,
    }

    save_lesson(lesson_id, lesson_data)
    return {
        "message": "Draft lesson created and ready for teacher review.",
        "lesson_id": lesson_id,
        "status": lesson_data["status"],
        "data": lesson_data,
    }


@app.get("/api/lessons/{lesson_id}", summary="Get Lesson Details for Teacher Review")
def get_lesson_for_review(lesson_id: str):
    lesson_data = load_lesson(lesson_id)
    return lesson_data


@app.put("/api/lessons/{lesson_id}/edit", summary="Inline Edit Lesson Content (Draft State Only)")
def inline_edit_lesson(lesson_id: str, edit_payload: InlineEditRequest):
    lesson_data = load_lesson(lesson_id)

    # Approved செய்யப்பட்ட பாடத்தை எடிட் செய்ய அனுமதிக்கக் கூடாது
    if lesson_data.get("status") == "APPROVED":
        raise HTTPException(
            status_code=403,
            detail="Lesson is already APPROVED and locked. Cannot edit published content.",
        )

    # Inline edits-ஐ அப்டேட் செய்தல்
    if edit_payload.unit_title is not None:
        lesson_data["unit_title"] = edit_payload.unit_title

    if edit_payload.topics is not None:
        lesson_data["topics"] = [topic.model_dump() for topic in edit_payload.topics]

    if edit_payload.teacher_notes is not None:
        lesson_data["teacher_notes"] = edit_payload.teacher_notes

    lesson_data["status"] = "DRAFT"
    lesson_data["updated_at"] = datetime.now().isoformat()

    save_lesson(lesson_id, lesson_data)
    return {
        "message": "Lesson content updated inline (Draft saved).",
        "lesson_id": lesson_id,
        "status": lesson_data["status"],
        "data": lesson_data,
    }