# Syllabus Upload UI (M2-N03)

URL: `/ui/dashboards/syllabus-upload-ui/?course=<id>` (Teacher only)

| Part | API |
|---|---|
| Course picker (pre-selected from `?course=`) | `GET /api/teacher/courses` |
| Drag-and-drop zone or click to choose (PDF / DOCX / TXT, 5 MB, checked in the browser too) | |
| Paste box for syllabus text | |
| "Upload & extract topics" shows units and topics as an expandable list | `POST /api/teacher/courses/{id}/syllabus` |
| Existing topics load when a course is chosen; topics with a lesson are marked | `GET /api/teacher/courses/{id}/topics` |
| "Generate lessons with AI" starts the job and opens the progress screen (M2-N04) | `POST /api/teacher/courses/{id}/generate` |

API errors are shown as returned (no units found, 5 MB limit, lessons already exist, AI not configured).

Implemented by Poojidth Kumar S (guide approved).
