import json
import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="LearnX Teacher Approval & Publish Workflow API", version="1.0")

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


class ApprovalRequest(BaseModel):
    approved_by: str
    approval_remarks: Optional[str] = "Verified and approved for hologram class."


class RejectionRequest(BaseModel):
    rejected_by: str
    reason: str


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

@app.post("/api/lessons/draft", summary="Create Lesson in DRAFT State")
def create_draft_lesson(payload: DraftLessonCreate):
    lesson_id = f"LES-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now().isoformat()

    lesson_data = {
        "lesson_id": lesson_id,
        "syllabus_id": payload.syllabus_id,
        "subject_name": payload.subject_name,
        "unit_number": payload.unit_number,
        "unit_title": payload.unit_title,
        "status": "DRAFT",
        "is_locked": False,
        "approved_by": None,
        "approved_at": None,
        "approval_remarks": "",
        "rejection_reason": "",
        "teacher_notes": "",
        "topics": [topic.model_dump() for topic in payload.topics],
        "created_at": now,
        "updated_at": now,
    }

    save_lesson(lesson_id, lesson_data)
    return {
        "message": "Draft lesson created.",
        "lesson_id": lesson_id,
        "status": lesson_data["status"],
        "is_locked": lesson_data["is_locked"],
    }


@app.put("/api/lessons/{lesson_id}/edit", summary="Edit Lesson (Blocked if APPROVED/Locked)")
def edit_lesson(lesson_id: str, edit_payload: InlineEditRequest):
    lesson_data = load_lesson(lesson_id)

    # Do not allow editing an approved and locked lesson
    if lesson_data.get("status") == "APPROVED" or lesson_data.get("is_locked") is True:
        raise HTTPException(
            status_code=403,
            detail="LOCKED: This lesson is already APPROVED and published. Editing is disabled.",
        )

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
        "message": "Lesson updated in DRAFT state.",
        "lesson_id": lesson_id,
        "status": lesson_data["status"],
    }


@app.post("/api/lessons/{lesson_id}/approve", summary="Approve & Publish Lesson (Draft -> Approved Lock)")
def approve_and_publish_lesson(lesson_id: str, approval: ApprovalRequest):
    lesson_data = load_lesson(lesson_id)

    if lesson_data.get("status") == "APPROVED" and lesson_data.get("is_locked"):
        raise HTTPException(
            status_code=400,
            detail="Lesson is already APPROVED and locked.",
        )

    now = datetime.now().isoformat()
    lesson_data["status"] = "APPROVED"
    lesson_data["is_locked"] = True
    lesson_data["approved_by"] = approval.approved_by
    lesson_data["approved_at"] = now
    lesson_data["approval_remarks"] = approval.approval_remarks
    lesson_data["rejection_reason"] = ""
    lesson_data["updated_at"] = now

    save_lesson(lesson_id, lesson_data)
    return {
        "message": "Lesson APPROVED, locked, and published for students & hologram playback.",
        "lesson_id": lesson_id,
        "status": lesson_data["status"],
        "is_locked": lesson_data["is_locked"],
        "approved_by": lesson_data["approved_by"],
        "approved_at": lesson_data["approved_at"],
    }


@app.post("/api/lessons/{lesson_id}/reject", summary="Reject Lesson with Feedback")
def reject_lesson(lesson_id: str, rejection: RejectionRequest):
    lesson_data = load_lesson(lesson_id)

    if lesson_data.get("status") == "APPROVED" and lesson_data.get("is_locked"):
        raise HTTPException(
            status_code=403,
            detail="Cannot reject an already APPROVED and locked lesson.",
        )

    now = datetime.now().isoformat()
    lesson_data["status"] = "REJECTED"
    lesson_data["is_locked"] = False
    lesson_data["rejection_reason"] = f"[{rejection.rejected_by}]: {rejection.reason}"
    lesson_data["updated_at"] = now

    save_lesson(lesson_id, lesson_data)
    return {
        "message": "Lesson rejected and returned for revision.",
        "lesson_id": lesson_id,
        "status": lesson_data["status"],
        "rejection_reason": lesson_data["rejection_reason"],
    }


@app.get("/api/lessons/published/all", summary="List All Approved & Published Lessons")
def list_published_lessons():
    published = []
    for filename in os.listdir(LESSONS_DIR):
        if filename.endswith(".json"):
            with open(os.path.join(LESSONS_DIR, filename), "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("status") == "APPROVED" and data.get("is_locked") is True:
                    published.append(data)
    return {"total_published": len(published), "lessons": published}
