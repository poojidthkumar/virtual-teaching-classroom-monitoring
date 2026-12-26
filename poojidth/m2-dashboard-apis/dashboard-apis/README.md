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

## M2-P03: AI generation progress polling

| Endpoint | Purpose |
|---|---|
| `POST /api/teacher/courses/{id}/generate` | Starts a background job that drafts one lesson per topic without a lesson (202). 409 if no topics, nothing to do, or a job is already running; 503 if `LLM_API_KEY` is not set |
| `GET /api/teacher/generation-jobs/{job_id}` | `status` (queued, running, completed, failed), `total_topics`, `done_topics`, `failed_topics`, `percent`, `current_topic`, `error`, and four `steps` for the checklist: Read syllabus, Extract topics, Write lessons, Ready for review |
| `GET /api/teacher/courses/{id}/generation-jobs/latest` | The course's most recent job (to resume the progress screen) |

Each lesson stores the full package from Girishnath's services as JSON: explanation,
examples, activities, quiz and spoken script. Lessons start as `draft`. A topic that
fails twice is skipped and reported in `error`; the rest continue. Jobs left running
when the server stops are marked failed at the next start.

Code: `backend/app/api/generation.py`, `backend/app/services/lesson_generation.py`, `backend/app/models/generation.py`
Tests: `backend/tests/test_generation.py` (fake LLM, no API key needed)

## M2-P05: Unit-wise lesson content (fetch and update)

| Endpoint | Purpose |
|---|---|
| `GET /api/teacher/courses/{id}/lessons` | Lessons grouped by unit with status, and counts per status (review sidebar) |
| `GET /api/teacher/lessons/{id}` | Full lesson: title, explanation, examples, activities, quiz, spoken script, status, feedback, `locked` |
| `PATCH /api/teacher/lessons/{id}` | Edit any part; allowed for draft and rejected lessons (rejected becomes draft); quiz needs 4 options and an answer 0 to 3 |
| `POST /api/teacher/lessons/{id}/approve` | Publishes to students and locks the lesson (409 if already approved, 422 if no explanation) |
| `POST /api/teacher/lessons/{id}/reject` | Needs feedback (5+ characters) |
| `POST /api/teacher/lessons/{id}/regenerate` | AI rebuilds the content; back to draft (503 without `LLM_API_KEY`, 502 if the AI output is invalid) |

Lock rules follow Nandha's M1-N07 approval workflow. Code: `backend/app/api/lesson_review.py`.
Tests: `backend/tests/test_approval.py` (replaces the placeholder that was skipped until these routes existed).

## M2-P04: Student Dashboard (enrolled courses and completion %)

| Endpoint | Purpose |
|---|---|
| `GET /api/student/dashboard` | Counts (enrolled courses, available lessons, completed, overall %), the "Continue learning" lesson, and one card per enrolled course with completion % |
| `GET /api/student/courses/catalog` | Courses that have at least one approved lesson, with `enrolled` flag (enrollment list) |
| `POST /api/student/courses/{id}/enroll` / `DELETE ...` | Enroll (201, 409 if already) / leave (204) |
| `GET /api/student/courses/{id}/lessons` | **Approved lessons only**, by unit, with `completed`; 404 unless enrolled |
| `GET /api/student/lessons/{id}` | Content of an approved lesson for the Lesson View (M2-K05); records it as last opened |
| `POST /api/student/lessons/{id}/complete` | Marks an approved lesson of an enrolled course completed (idempotent) |

Completion % = completed approved lessons ÷ approved lessons. Draft, pending and rejected lessons
never reach a student (Karthikeyan's M1-K07 rule, now enforced by the API).
New tables: `enrollments`, `lesson_progress`. Tests: `backend/tests/test_student_learning.py`.

## M2-P06: Administrator and device status

| Endpoint | Purpose |
|---|---|
| `GET /api/admin/users` | Accounts by name; `search` (name, email), `role`, `active`, `limit`, `offset`; counts per role and of disabled accounts |
| `POST /api/admin/users` | Create a teacher or student, also when public registration is closed |
| `PATCH /api/admin/users/{id}` | Name, role, `is_active` |
| `PUT /api/admin/users/{id}/password` | New password (rules of `manage_user`: 10 characters, not easy to guess) |
| `GET /api/admin/system-status` | Quick status of services and devices; sends nothing online |
| `POST /api/admin/system-status/check` | Full check: one short question to the AI, one short sentence to the voice service |
| `PUT /api/devices/{kind}` | The classroom computer (teacher or administrator) reports camera, microphone, speaker or hologram fan |

Rules:
- Administrators are created and changed only on the server (`create_admin`, `manage_user`), so nobody can lock out the last one.
- Accounts are disabled, not deleted. A disabled user is signed out at once; courses and progress stay.
- The role stays when a teacher has courses or a student is enrolled.
- After a new password, an older login of that user stays valid for up to 60 minutes. To end it at once, disable the account first.
- Status words: `ok`, `problem`, `off` (not set up), `unknown` (never checked, or longer than a day ago). Keys and links are never returned.
- The server cannot see classroom devices, so it shows only what the classroom computer reported. Live Monitoring reports the
  camera at each start. Microphone, speaker and fan follow with the screen M2-N08 and M3-K06; until then they are "Not checked yet".

Code: `backend/app/api/{admin,devices}.py`, `backend/app/services/health.py`. Tests: `backend/tests/test_admin_system.py`.
