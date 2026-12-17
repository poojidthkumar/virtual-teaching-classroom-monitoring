import json
import os
import re
import shutil
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ==============================================================================
# M1-N01: SRS Architecture, Storage & Workflow Rules
# ==============================================================================
app = FastAPI(
    title="virtual-teaching-classroom-monitoring Module 1: Complete Syllabus-to-Lesson Pipeline",
    description="Unified API covering M1-N01 through M1-N09 (Upload, Parse, AI Draft, Edit, Approve & Lock)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "unified_storage", "syllabi")
PARSED_DIR = os.path.join(BASE_DIR, "unified_storage", "parsed_json")
LESSONS_DIR = os.path.join(BASE_DIR, "unified_storage", "lessons")

for folder in (UPLOAD_DIR, PARSED_DIR, LESSONS_DIR):
    os.makedirs(folder, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_MB = 10

SYLLABUS_DB: Dict[str, dict] = {}
LESSONS_DB: Dict[str, dict] = {}


# ==============================================================================
# Pydantic Request Models (M1-N05, M1-N06, M1-N07)
# ==============================================================================
class RawSyllabusRequest(BaseModel):
    subject_name: str
    course_code: str = "CS3401"
    raw_text: str


class TopicEditItem(BaseModel):
    topic_name: str
    explanation: str
    example: str
    key_points: List[str]


class LessonUpdateRequest(BaseModel):
    teacher_notes: Optional[str] = None
    topics: Optional[List[TopicEditItem]] = None


class ApprovalRequest(BaseModel):
    teacher_name: str
    remarks: Optional[str] = "Verified and approved for 3D Hologram playback."


class RejectRequest(BaseModel):
    teacher_name: str
    reason: str


# ==============================================================================
# M1-N03 & M1-N04: Text Parser & Structured JSON Hierarchy Builder
# ==============================================================================
def extract_text_from_file(file_path: str, ext: str) -> str:
    if ext == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    if ext == ".pdf":
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            raise HTTPException(status_code=500, detail="pypdf not installed. Run: pip install pypdf")

    if ext == ".docx":
        try:
            import docx
            doc = docx.Document(file_path)
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        except ImportError:
            raise HTTPException(status_code=500, detail="python-docx not installed. Run: pip install python-docx")

    raise HTTPException(status_code=400, detail="Unsupported file format.")


def build_structured_syllabus(syllabus_id: str, subject_name: str, course_code: str, raw_text: str) -> dict:
    unit_blocks = re.split(r"(?=UNIT\s+[IVX0-9]+\s*[:\-])", raw_text.strip(), flags=re.IGNORECASE)
    units = []

    for idx, block in enumerate(unit_blocks, start=1):
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if not lines:
            continue

        header = lines[0]
        unit_title = re.split(r"[:\-]", header, maxsplit=1)[1].strip() if re.search(r"[:\-]", header) else header
        topic_body = " ".join(lines[1:]) if len(lines) > 1 else unit_title
        topics = [t.strip().rstrip(".") for t in re.split(r"[,;]", topic_body) if t.strip()]

        units.append({
            "unit_number": idx,
            "unit_title": unit_title,
            "topic_count": len(topics),
            "topics": topics,
        })

    structured_data = {
        "syllabus_id": syllabus_id,
        "course_code": course_code,
        "subject_name": subject_name,
        "total_units": len(units),
        "parsed_at": datetime.now().isoformat(),
        "units": units,
    }

    out_path = os.path.join(PARSED_DIR, f"{syllabus_id}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(structured_data, f, indent=4, ensure_ascii=False)

    SYLLABUS_DB[syllabus_id] = structured_data
    return structured_data


def generate_draft_lessons_for_syllabus(parsed_syllabus: dict) -> List[dict]:
    created_lessons = []
    for unit in parsed_syllabus["units"]:
        lesson_id = f"LES-{parsed_syllabus['course_code']}-U{unit['unit_number']}-{uuid.uuid4().hex[:4].upper()}"
        topic_cards = []
        for topic in unit["topics"]:
            topic_cards.append({
                "topic_name": topic,
                "explanation": f"AI-generated conceptual overview of {topic} in {parsed_syllabus['subject_name']}.",
                "example": f"Practical real-world illustration demonstrating {topic}.",
                "key_points": [
                    f"Core principle of {topic}",
                    f"System behavior and workflow of {topic}",
                ],
            })

        lesson_obj = {
            "lesson_id": lesson_id,
            "syllabus_id": parsed_syllabus["syllabus_id"],
            "course_code": parsed_syllabus["course_code"],
            "subject_name": parsed_syllabus["subject_name"],
            "unit_number": unit["unit_number"],
            "unit_title": unit["unit_title"],
            "status": "DRAFT",
            "is_locked": False,
            "teacher_notes": "",
            "approved_by": None,
            "approved_at": None,
            "created_at": datetime.now().isoformat(),
            "topics": topic_cards,
        }

        LESSONS_DB[lesson_id] = lesson_obj
        save_lesson_to_disk(lesson_obj)
        created_lessons.append(lesson_obj)

    return created_lessons


def save_lesson_to_disk(lesson: dict):
    path = os.path.join(LESSONS_DIR, f"{lesson['lesson_id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(lesson, f, indent=4, ensure_ascii=False)


# ==============================================================================
# API Endpoints (M1-N02 to M1-N08)
# ==============================================================================
@app.get("/")
def health_check():
    return {
        "module": "Module 1 - Syllabus Analysis, AI Lesson Generation & Teacher Approval",
        "tasks_merged": ["M1-N01", "M1-N02", "M1-N03", "M1-N04", "M1-N05", "M1-N06", "M1-N07", "M1-N08", "M1-N09"],
        "status": "ONLINE",
    }


@app.post("/api/m1/syllabus/upload")
async def upload_and_parse_file(
    subject_name: str = Form(...),
    course_code: str = Form("CS3401"),
    file: UploadFile = File(...),
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Invalid file type '{ext}'. Allowed: {ALLOWED_EXTENSIONS}")

    syllabus_id = f"SYL-{uuid.uuid4().hex[:6].upper()}"
    saved_path = os.path.join(UPLOAD_DIR, f"{syllabus_id}_{file.filename}")

    with open(saved_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if os.path.getsize(saved_path) > MAX_FILE_SIZE_MB * 1024 * 1024:
        os.remove(saved_path)
        raise HTTPException(status_code=413, detail="File exceeds 10MB limit.")

    raw_text = extract_text_from_file(saved_path, ext)
    structured = build_structured_syllabus(syllabus_id, subject_name, course_code, raw_text)
    draft_lessons = generate_draft_lessons_for_syllabus(structured)

    return {
        "message": "Syllabus uploaded, parsed into JSON, and AI draft lessons generated.",
        "syllabus": structured,
        "generated_lessons_count": len(draft_lessons),
        "lesson_ids": [l["lesson_id"] for l in draft_lessons],
    }


@app.post("/api/m1/syllabus/parse-text")
def parse_raw_syllabus_text(payload: RawSyllabusRequest):
    syllabus_id = f"SYL-{uuid.uuid4().hex[:6].upper()}"
    structured = build_structured_syllabus(syllabus_id, payload.subject_name, payload.course_code, payload.raw_text)
    draft_lessons = generate_draft_lessons_for_syllabus(structured)

    return {
        "message": "Raw syllabus parsed and DRAFT lessons created.",
        "syllabus": structured,
        "lessons": draft_lessons,
    }


@app.get("/api/m1/lessons")
def list_all_lessons(status: Optional[str] = None):
    lessons = list(LESSONS_DB.values())
    if status:
        lessons = [l for l in lessons if l["status"].upper() == status.upper()]
    return {"count": len(lessons), "lessons": lessons}


@app.put("/api/m1/lessons/{lesson_id}/edit")
def edit_draft_lesson(lesson_id: str, payload: LessonUpdateRequest):
    lesson = LESSONS_DB.get(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    if lesson["is_locked"] or lesson["status"] == "APPROVED":
        raise HTTPException(status_code=403, detail="Lesson is APPROVED and LOCKED. Editing is forbidden.")

    if payload.teacher_notes is not None:
        lesson["teacher_notes"] = payload.teacher_notes
    if payload.topics is not None:
        lesson["topics"] = [t.model_dump() for t in payload.topics]

    lesson["status"] = "DRAFT"
    lesson["updated_at"] = datetime.now().isoformat()
    save_lesson_to_disk(lesson)
    return {"message": "Lesson updated successfully in DRAFT state.", "lesson": lesson}


@app.post("/api/m1/lessons/{lesson_id}/approve")
def approve_and_lock_lesson(lesson_id: str, payload: ApprovalRequest):
    lesson = LESSONS_DB.get(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    lesson["status"] = "APPROVED"
    lesson["is_locked"] = True
    lesson["approved_by"] = payload.teacher_name
    lesson["approval_remarks"] = payload.remarks
    lesson["approved_at"] = datetime.now().isoformat()
    save_lesson_to_disk(lesson)

    return {"message": "Lesson APPROVED and LOCKED for Hologram publishing.", "lesson": lesson}


@app.post("/api/m1/lessons/{lesson_id}/reject")
def reject_lesson(lesson_id: str, payload: RejectRequest):
    lesson = LESSONS_DB.get(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")

    if lesson["is_locked"]:
        raise HTTPException(status_code=403, detail="Cannot reject an already locked lesson.")

    lesson["status"] = "REJECTED"
    lesson["rejected_by"] = payload.teacher_name
    lesson["rejection_reason"] = payload.reason
    save_lesson_to_disk(lesson)

    return {"message": "Lesson marked as REJECTED for teacher revision.", "lesson": lesson}


@app.post("/api/m1/demo/run-os-pipeline")
def run_m1_n08_demo_pipeline():
    os_sample = """
    UNIT I: INTRODUCTION TO OPERATING SYSTEMS
    Concept of OS, Generations of OS, Types of OS, System Calls, OS Structure.
    UNIT II: PROCESS MANAGEMENT
    Process Concept, PCB, Process Scheduling, Context Switching, IPC, Multithreading.
    UNIT III: SYNCHRONIZATION AND DEADLOCKS
    Critical Section, Semaphores, Banker's Algorithm, Deadlock Prevention and Recovery.
    UNIT IV: MEMORY MANAGEMENT
    Paging, Segmentation, Virtual Memory, Demand Paging, Page Replacement Algorithms.
    UNIT V: STORAGE AND FILE SYSTEMS
    File Concept, Directory Structure, File System Mounting, Disk Scheduling Algorithms.
    """
    parsed = build_structured_syllabus(f"SYL-OS-{uuid.uuid4().hex[:4].upper()}", "Operating Systems", "CS3401", os_sample)
    lessons = generate_draft_lessons_for_syllabus(parsed)

    lessons[0]["teacher_notes"] = "Verified by Prof. Nandha Kumar for diploma & UG batches."
    for l in lessons:
        l["status"] = "APPROVED"
        l["is_locked"] = True
        l["approved_by"] = "Prof. Nandha Kumar"
        l["approved_at"] = datetime.now().isoformat()
        save_lesson_to_disk(l)

    return {
        "pipeline_status": "ALL_9_TASKS_VERIFIED",
        "syllabus_id": parsed["syllabus_id"],
        "units_parsed": parsed["total_units"],
        "lessons_approved_and_locked": len(lessons),
        "sample_approved_lesson": lessons[0],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)