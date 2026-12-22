# Student Dashboard UI (M2-K03, M2-K04)

URL: `/ui/student/student-dashboard/` (Student only; the student's home screen after login)

## M2-K03: Continue Learning bar & course cards grid

| Part | Data (M2-P04) |
|---|---|
| Continue Learning bar: next unfinished lesson, course, unit, course progress, Continue button | `GET /api/student/dashboard` → `continue_learning` |
| Stats: enrolled courses, lessons available, completed, overall % | `counts` |
| Course cards: teacher, approved lesson count, progress bar and % | `courses` |

The Continue / Open course buttons link to the Lesson View (M2-K05) once it is ready.

Implemented by Poojidth Kumar S (guide approved).
