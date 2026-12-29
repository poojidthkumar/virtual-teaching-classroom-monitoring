# API Contract (draft)

Fill as endpoints are built. Backend owner: Poojidth.

| Method | Endpoint | Purpose | Owner task |
|---|---|---|---|
| POST | /api/auth/register | User registration | M1-P03 |
| POST | /api/auth/login | JWT login | M1-P04 |
| POST | /api/auth/renew | New token before the old one ends; 403 when the login is older than 12 hours | M2-P07 |
| GET | /api/auth/me | Current user | M1-P04 |
| GET/POST/PATCH/DELETE | /api/teacher/courses[/{id}] | Teacher course CRUD | M1-P06 |
| GET | /api/teacher/dashboard/summary | Teacher Dashboard counts, courses, alerts | M2-P02 |
| POST | /api/teacher/lessons/regenerate | Regenerate one topic | M1-G06 |
| POST | /api/teacher/courses/{id}/syllabus | Upload PDF/DOCX/TXT or text; topics saved | M1 integration (N02-N05) |
| GET | /api/teacher/courses/{id}/topics | Topics grouped by unit | M1 integration |
| POST | /api/teacher/courses/{id}/generate | Start AI lesson generation job (202). Optional body: `topic_ids`, `options` (`method`, `own_method` text for the method `own`, `quiz_questions` 1-10, `quiz_level`) | M1 integration (G03-G07) |
| GET | /api/teacher/courses/{id}/lesson-options | Teaching method and quiz options last used for the course | M2-N03 |
| GET | /api/teacher/generation-jobs/{job_id} | Generation progress for polling | M2-P03 |
| GET | /api/teacher/courses/{id}/generation-jobs/latest | Latest job of a course | M2-P03 |
| GET | /api/teacher/courses/{id}/lessons | Lessons grouped by unit, with status counts | M2-P05 |
| GET / PATCH | /api/teacher/lessons/{id} | Read / edit lesson content (draft or rejected only) | M2-P05 |
| POST | /api/teacher/lessons/{id}/approve | Draft -> Approved (published, locked) | M2-P05 (M1-N07 rules) |
| POST | /api/teacher/lessons/{id}/reject | -> Rejected with feedback | M2-P05 (M1-N07 rules) |
| POST | /api/teacher/lessons/{id}/regenerate | Rebuild content with the AI -> Draft | M2-P05 |
| DELETE | /api/teacher/lessons/{id} | Remove a lesson that is not published; its topic stays | M2-N06 |
| GET | /api/student/dashboard | Enrolled courses, completion %, continue learning | M2-P04 |
| GET | /api/student/courses/catalog | Courses with approved lessons, then courses in review (`coming_soon`), with `enrolled_count` | M2-P04 / K04 |
| POST / DELETE | /api/student/courses/{id}/enroll | Enroll / leave a course | M2-P04 / K04 |
| GET | /api/student/courses/{id}/lessons | APPROVED lessons only, by unit, with completion | M2-P04 |
| GET | /api/student/lessons/{id} | Content of an APPROVED lesson (script, `lines` to speak, activities, quiz); records it as last opened | M2-P04 / K05 |
| GET | /api/student/lessons/{id}/translation?language=ta\|te | Tamil or Telugu script (`ready`, `message`, `sentences`). 202 with `ready: false` while it is being prepared: ask again. 502 after three unusable AI answers | M2-K08 |
| GET | /api/teacher/courses/{id}/translations | Approved lessons ready in Tamil and Telugu, and what is still waiting | M2-N05 |
| GET | /api/student/lessons/{id}/speech/{index}?language=en\|ta\|te&voice=male\|female | Voice of one line: base64 MP3 and word times; 503 when the voice service is not available | M2-K08 |
| PUT | /api/student/lessons/{id}/position | Remember the line where the student stopped | M2-K08 |
| POST | /api/student/lessons/{id}/complete | Mark an approved lesson completed | M2-P04 |
| GET | /api/classes/{id} | Class page: cover, announcements, lessons, people. Own teacher or enrolled student; student names for the teacher only | review part 2 |
| PUT / POST | /api/teacher/courses/{id}/look, /cover | Template of the cover, or own picture (JPG, PNG, WebP, 3 MB) | review part 2 |
| POST / DELETE | /api/teacher/courses/{id}/posts, /api/teacher/posts/{id} | Announcements | review part 2 |
| GET / POST / DELETE | /api/teacher/lessons/{id}/references, /api/teacher/references/{id} | Image, video or link on an official website | review part 2 |
| GET | /api/teacher/logbook | Tasks, last 200 entries, state of the Google Sheet | review part 2 |
| POST / PATCH | /api/teacher/tasks[/{id}] | Assign a task to the teacher or the virtual teacher; mark it done | review part 2 |
| GET | /api/public/intro/{student\|teacher}[/speech/{index}] | Fixed introduction of the hologram teacher, no sign-in | review part 2 |
| GET | /api/public/covers/{name} | Course picture | review part 2 |
| POST / PATCH / DELETE | /api/sessions[/{id}] | Start a monitored class (`course_id`, `lesson_id`, `source` camera or demo); sign of life, students in view, end; remove | M2-G06 |
| POST | /api/events | Store one event or a list of up to 200 (`shared/event-schema.json`); all or nothing | M2-G06 (M4-K03 connects YOLO) |
| GET | /api/events/live?after={id} | Running class and its events above this id. Own class; the administrator sees all | M2-G06 (M4-K04) |
| GET | /api/reports | Last 500 sessions with event totals, and the last 1000 doubts (`session_id` is null outside a monitored class); no student names | M2-G06, M2-G07 |
| POST | /api/doubt/ask | Student: `{lesson_id, question, language, sentence, previous_id}`; AI answer from the approved lesson as `sentences` with their English `meanings`. 429 after 10 in a minute, 502/503 without an answer (the doubt stays stored) | M2-G07, M2-N07 |
| POST | /api/doubt/check | `{text}` → `{respectful}`; nothing is stored. A rude doubt gets `respectful: false` from `/ask` too | M2-N07 |
| GET | /api/doubt/say/{name} | Instruction of the teacher (`interrupted`, `continue`, `respect1..3`) with sound, `?language=&voice=` | M2-N07 |
| GET | /api/doubt/{id}/speech/{index} | One sentence of the own answer as sound, `?voice=male` or `female` | M2-G07 |
| PUT / DELETE | /api/teacher/lessons/{id}/video | Store (form field `file`, MP4, 500 MB) or remove the video of an own approved lesson. 409, 413, 422 | M3-P01 |
| GET | /api/lessons/{id}/video | `url`, `size_bytes`, `saved_at`; teacher of the course or enrolled student. 404 without a video | M3-P01 |
| GET | /api/lessons/{id}/video/file?ticket= | The MP4 with `Range` (206). The address from the line above works for 4 hours | M3-P01 |
| GET / POST | /api/admin/users | Accounts with `search`, `role`, `active`, `limit`, `offset` and counts / create a teacher or student | M2-P06 |
| PATCH | /api/admin/users/{id} | Name, role, `is_active`. 409 for administrators, and for a role change of a user with courses | M2-P06 |
| PUT | /api/admin/users/{id}/password | New password for a user who forgot it | M2-P06 |
| GET | /api/admin/system-status | Database, AI, voice, storage, Google Sheet; camera, microphone, speaker, hologram fan. Quick, nothing goes online | M2-P06 |
| POST | /api/admin/system-status/check | The same, and really asks the AI and the voice service once | M2-P06 |
| PUT | /api/devices/{camera\|microphone\|speaker\|hologram_fan} | The classroom computer reports a device (`working`, `detail`) | M2-P06 (M3-K06 adds the fan) |
| DELETE | /api/admin/users/{id} | Delete an account. 409 for administrators and for teachers with courses | M2-N08 |
| GET | /api/admin/tables | Tables with their columns and number of records (without accounts) | M2-N08 |
| GET / POST | /api/admin/tables/{table}/rows | Records with `search`, `limit`, `offset` / create one | M2-N08 |
| GET / PATCH / DELETE | /api/admin/tables/{table}/rows/{id} | Read in full, change, delete | M2-N08 |
| POST | /api/teacher/courses/{id}/topics/combine | 2 to 10 topics, or their lesson drafts, become one (`topic_ids`, `name`) | review 3 |
| GET | /api/library | Documents of the Reading Room; `live: false` = stored list | review 3 |
| POST | /api/syllabus/upload | Upload PDF/DOCX | M1-N02 |
| POST | /api/lessons/generate | Trigger AI lesson generation | M1-G03 |
| POST | /api/doubt/ask | Extend the M2 version: longer history, speed | M5-K02, M5-K04, M5-K06 |
