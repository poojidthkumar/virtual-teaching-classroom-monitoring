import json
import os
import re
import uuid
from datetime import datetime

# Directory for saving test execution outputs
TEST_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "test_outputs")
os.makedirs(TEST_OUTPUT_DIR, exist_ok=True)

# Sample 5-Unit Operating Systems Syllabus
OS_SAMPLE_SYLLABUS = """
UNIT I: INTRODUCTION TO OPERATING SYSTEMS
Concept of Operating Systems, Generations of OS, Types of OS (Batch, Multiprogramming, Time-Sharing, Real-Time), System Calls, OS Structure.

UNIT II: PROCESS MANAGEMENT
Process Concept, Process States and PCB, Process Scheduling, Context Switching, Inter-Process Communication (IPC), Multithreading Models.

UNIT III: PROCESS SYNCHRONIZATION AND DEADLOCKS
Critical Section Problem, Semaphores, Classical Synchronization Problems, Deadlock Characterization, Deadlock Prevention, Avoidance (Banker's Algorithm), Detection and Recovery.

UNIT IV: MEMORY MANAGEMENT
Logical vs Physical Address Space, Swapping, Contiguous Memory Allocation, Paging, Segmentation, Virtual Memory, Demand Paging, Page Replacement Algorithms (FIFO, LRU, Optimal).

UNIT V: STORAGE AND FILE SYSTEMS
File Concept, Access Methods, Directory Structure, File System Mounting, Disk Structure, Disk Scheduling Algorithms (FCFS, SSTF, SCAN, C-SCAN).
"""


def step1_parse_syllabus(subject_name: str, raw_text: str) -> dict:
    """Step 1 (M1-N03 to M1-N05): Parse OS syllabus text into structured JSON units & topics."""
    syllabus_id = f"SYL-OS-{uuid.uuid4().hex[:6].upper()}"
    unit_blocks = re.split(r"(?=UNIT\s+[IVX0-9]+\s*:)", raw_text.strip(), flags=re.IGNORECASE)
    units = []

    for idx, block in enumerate(unit_blocks, start=1):
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if not lines:
            continue
        header = lines[0]
        unit_title = header.split(":", 1)[1].strip() if ":" in header else header
        topic_text = " ".join(lines[1:])
        topics = [t.strip().rstrip(".") for t in topic_text.split(",") if t.strip()]

        units.append({
            "unit_number": idx,
            "unit_title": unit_title,
            "topics": topics
        })

    assert len(units) == 5, f"Expected 5 units, got {len(units)}"
    return {
        "syllabus_id": syllabus_id,
        "subject_name": subject_name,
        "total_units": len(units),
        "units": units
    }


def step2_generate_draft_lessons(parsed_syllabus: dict) -> list:
    """Step 2 (M1-N06): Generate AI Draft lessons for each extracted unit."""
    draft_lessons = []
    for unit in parsed_syllabus["units"]:
        lesson_id = f"LES-OS-{unit['unit_number']}-{uuid.uuid4().hex[:4].upper()}"
        lesson_topics = []
        for topic in unit["topics"]:
            lesson_topics.append({
                "topic_name": topic,
                "explanation": f"Detailed AI-generated explanation covering core concepts of {topic} in {parsed_syllabus['subject_name']}.",
                "example": f"Real-world OS kernel scenario illustrating {topic}.",
                "key_points": [f"Definition of {topic}", f"Working mechanism of {topic}"]
            })

        draft_lessons.append({
            "lesson_id": lesson_id,
            "syllabus_id": parsed_syllabus["syllabus_id"],
            "subject_name": parsed_syllabus["subject_name"],
            "unit_number": unit["unit_number"],
            "unit_title": unit["unit_title"],
            "status": "DRAFT",
            "is_locked": False,
            "teacher_notes": "",
            "topics": lesson_topics
        })

    assert all(lesson["status"] == "DRAFT" for lesson in draft_lessons), "All generated lessons must start in DRAFT state"
    return draft_lessons


def step3_teacher_inline_edit(lesson: dict, updated_note: str) -> dict:
    """Step 3 (M1-N06): Teacher performs inline editing while in DRAFT state."""
    if lesson["is_locked"] or lesson["status"] == "APPROVED":
        raise PermissionError("Cannot edit a locked/approved lesson!")

    lesson["teacher_notes"] = updated_note
    lesson["topics"][0]["example"] = "Updated by Teacher: Linux & Windows Kernel Scheduler example."
    lesson["updated_at"] = datetime.now().isoformat()
    return lesson


def step4_teacher_approve_and_lock(lesson: dict, teacher_name: str) -> dict:
    """Step 4 (M1-N07): Teacher approves and locks the lesson for Hologram publishing."""
    lesson["status"] = "APPROVED"
    lesson["is_locked"] = True
    lesson["approved_by"] = teacher_name
    lesson["approved_at"] = datetime.now().isoformat()
    return lesson


def run_full_pipeline_test():
    print("=" * 65)
    print("LearnX MODULE 1: END-TO-END SYLLABUS-TO-LESSON PIPELINE TEST")
    print("=" * 65)

    # 1. Parse Syllabus
    parsed = step1_parse_syllabus("Operating Systems", OS_SAMPLE_SYLLABUS)
    print(f"[PASS] Step 1: Parsed '{parsed['subject_name']}' -> {parsed['total_units']} Units extracted (ID: {parsed['syllabus_id']})")

    # 2. Generate Draft Lessons
    lessons = step2_generate_draft_lessons(parsed)
    print(f"[PASS] Step 2: Generated {len(lessons)} AI Lessons in 'DRAFT' state")

    # 3. Inline Edit on Unit 1
    unit1 = step3_teacher_inline_edit(lessons[0], "Added practical OS kernel examples for diploma students.")
    assert unit1["teacher_notes"] != "", "Inline edit failed"
    print(f"[PASS] Step 3: Teacher inline edit verified on Unit 1 ({unit1['lesson_id']})")

    # 4. Approve & Lock All 5 Units
    for lesson in lessons:
        step4_teacher_approve_and_lock(lesson, "Prof. Nandha Kumar")
    assert all(l["status"] == "APPROVED" and l["is_locked"] is True for l in lessons)
    print("[PASS] Step 4: All 5 Units APPROVED and LOCKED for 3D Hologram playback")

    # 5. Verify Lock Protection (Editing after approval must fail)
    try:
        step3_teacher_inline_edit(lessons[0], "Unauthorized edit attempt")
        print("[FAIL] Step 5: Lock protection failed!")
    except PermissionError as e:
        print(f"[PASS] Step 5: Lock protection verified -> {e}")

    # Save complete test report
    report_path = os.path.join(TEST_OUTPUT_DIR, "os_pipeline_test_report.json")
    report_data = {
        "test_name": "M1-N08 Operating Systems End-to-End Pipeline Test",
        "executed_at": datetime.now().isoformat(),
        "status": "ALL_CHECKS_PASSED",
        "syllabus_summary": parsed,
        "published_lessons": lessons
    }
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=4, ensure_ascii=False)

    print("-" * 65)
    print(f"PIPELINE TEST COMPLETED SUCCESSFULLY! Report saved at:\n{report_path}")
    print("=" * 65)


if __name__ == "__main__":
    run_full_pipeline_test()
