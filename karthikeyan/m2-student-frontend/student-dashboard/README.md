# Student Dashboard UI (M2-K03, M2-K04)

URL: `/ui/student/student-dashboard/` (Student only; the student's home screen after login)

## M2-K03: Continue Learning bar & course cards grid

| Part | Data (M2-P04) |
|---|---|
| Continue Learning bar: next unfinished lesson, course, unit, course progress, Continue button | `GET /api/student/dashboard` → `continue_learning` |
| Stats: enrolled courses, lessons available, completed, overall % | `counts` |
| Course cards: teacher, approved lesson count, progress bar and % | `courses` |

The Continue / Open course buttons link to the Lesson View (M2-K05) once it is ready.

## M2-K04: Course enrollment & approved-only filter (`enroll.js`)

| Part | API (M2-P04) |
|---|---|
| "Browse courses": only courses that have teacher-approved lessons, with an Enroll button | `GET /api/student/courses/catalog`, `POST /api/student/courses/{id}/enroll` |
| "Lessons" toggle on each enrolled card: approved lessons only, by unit, with completion ticks | `GET /api/student/courses/{id}/lessons` |
| "Leave course" (click twice to confirm) | `DELETE /api/student/courses/{id}/enroll` |

Draft, pending and rejected lessons never reach the browser: the API filters them out.

Implemented by Poojidth Kumar S (guide approved).
