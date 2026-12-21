# Teacher Dashboard UI (M2-N02)

URL: `/ui/dashboards/teacher-dashboard-ui/` (Teacher only; the teacher's home screen after login)

| Part | Data |
|---|---|
| Stats cards: courses, pending approvals, approved lessons, topics | `GET /api/teacher/dashboard/summary` → `counts` (M2-P02) |
| Course list with syllabus status and review progress bar | `courses` |
| Alerts panel (review work first, then reminders) | `alerts` |
| "+ New course" inline form | `POST /api/teacher/courses` (M1-P06), list refreshes |

Loading spinner, empty state, API errors shown with the request id, responsive below 1100 px.

Implemented by Poojidth Kumar S (guide approved).
