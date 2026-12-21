# Lesson Review & Approval UI (M2-N05, M2-N06)

URL: `/ui/dashboards/lesson-review-approval-ui/?course=<id>&lesson=<id>` (Teacher only)

## M2-N05: Review screen

| Part | API (M2-P05) |
|---|---|
| Course picker | `GET /api/teacher/courses` |
| Unit sidebar: lessons grouped by unit, status dot, filter All / Draft / Rejected / Approved | `GET /api/teacher/courses/{id}/lessons` |
| Editable form: title, explanation, two real-world examples, activities (one per line), mini-quiz (question, 4 options, correct answer radio), spoken script | `GET /api/teacher/lessons/{id}` |
| Save draft, unsaved-changes note, validation messages from the API | `PATCH /api/teacher/lessons/{id}` |
| Approved lessons open read-only with a "locked" badge; rejected lessons show the feedback | |

The URL keeps `?course=&lesson=` so a refresh reopens the same lesson.

## M2-N06: Approve & Publish, Regenerate, Reject (`actions.js`)

| Button | API | Result |
|---|---|---|
| Approve & Publish | `POST /api/teacher/lessons/{id}/approve` | Saves unsaved edits first, then publishes; the lesson becomes read-only |
| Regenerate | `POST /api/teacher/lessons/{id}/regenerate` | AI rewrites the lesson as a new draft (asks to click again if there are unsaved edits) |
| Reject | `POST /api/teacher/lessons/{id}/reject` | Inline box for the reason (5+ characters); the lesson shows the feedback |

Buttons hide on approved lessons. API errors (for example "AI not configured") appear above the form.

Implemented by Poojidth Kumar S (guide approved).
