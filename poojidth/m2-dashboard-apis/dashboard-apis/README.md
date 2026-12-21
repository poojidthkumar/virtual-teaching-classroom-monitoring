# Dashboard APIs (M2-P02 to M2-P06)

Code lives in the shared backend (`backend/app/api/`), tests in `backend/tests/`.

## M2-P02: Teacher Dashboard summary

`GET /api/teacher/dashboard/summary` (Teacher only)

| Field | Meaning |
|---|---|
| `counts.courses`, `courses_without_syllabus` | Stats cards |
| `counts.topics`, `lessons` | Topics and lessons across the teacher's courses |
| `counts.pending_approvals` | Lessons in `draft` or `pending` that need the teacher's review |
| `counts.approved_lessons`, `rejected_lessons` | Review results |
| `courses[]` | Up to 20 courses, newest first, with topic / lesson / pending / approved counts |
| `alerts[]` | `warning`: lessons waiting for review. `info`: course without a syllabus, rejected lessons to regenerate. Classroom camera alerts join in Module 4 |

Code: `backend/app/api/teacher_dashboard.py`, `backend/app/schemas/dashboard.py`
Tests: `backend/tests/test_teacher_dashboard.py` (empty dashboard, counts and alerts, own courses only, 401/403)
