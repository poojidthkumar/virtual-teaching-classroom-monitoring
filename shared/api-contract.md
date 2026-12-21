# API Contract (draft)

Fill as endpoints are built. Backend owner: Poojidth.

| Method | Endpoint | Purpose | Owner task |
|---|---|---|---|
| POST | /api/auth/register | User registration | M1-P03 |
| POST | /api/auth/login | JWT login | M1-P04 |
| GET | /api/auth/me | Current user | M1-P04 |
| GET/POST/PATCH/DELETE | /api/teacher/courses[/{id}] | Teacher course CRUD | M1-P06 |
| GET | /api/teacher/dashboard/summary | Teacher Dashboard counts, courses, alerts | M2-P02 |
| POST | /api/teacher/lessons/regenerate | Regenerate one topic | M1-G06 |
| POST | /api/syllabus/upload | Upload PDF/DOCX | M1-N02 |
| POST | /api/lessons/generate | Trigger AI lesson generation | M1-G03 |
| POST | /api/lessons/{id}/approve | Draft -> Approved | M1-N07 |
| POST | /api/events | Log classroom event | M4-K03 |
| GET | /api/events/live | Live event stream | M4-K04 |
| POST | /api/doubt/ask | Student doubt to LLM | M5-K02 |
