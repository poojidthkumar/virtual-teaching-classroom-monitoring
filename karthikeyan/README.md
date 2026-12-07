# Karthikeyan G - workspace

**Role:** MySQL database, student frontend, hologram hardware, event logging APIs, LLM doubt solving

Task sheet: [`docs/task-sheets/team-01-02.pdf`](../docs/task-sheets/team-01-02.pdf)  
Task IDs: `M1-K01` to `M5-K10` (48 tasks, 07-12-2026 to 10-02-2027)

**Rule:** Work only inside this folder. Need a change in someone else's folder? Ask them or raise a PR comment.

| Module | Folder | Task IDs | Contents |
|---|---|---|---|
| M1 | `m1-database/er-diagram/` | M1-K01 | Complete MySQL ER diagram |
| M1 | `m1-database/ddl-scripts/` | M1-K02, M1-K03 | SQL DDL for users, courses, lessons, topics, approval_status |
| M1 | `m1-database/seed-data/` | M1-K04 | Seed scripts: sample teacher, student, course records |
| M1 | `m1-database/queries-and-indexes/` | M1-K05, M1-K06, M1-K07 | Foreign keys, indexing, Approved vs Pending queries, draft-hidden tests |
| M1 | `m1-database/backup-and-data-dictionary/` | M1-K08 | Backup + database dictionary |
| M1 | `m1-database/integration-fixes/` | M1-K09 | DB/query bugs from Module 1 integration testing |
| M2 | `m2-student-frontend/login-ui/` | M2-K01, M2-K02 | Login UI with Teacher/Student/Admin tabs, token/role redirects |
| M2 | `m2-student-frontend/student-dashboard/` | M2-K03, M2-K04 | Student dashboard UI, enrollment, approved-only filter |
| M2 | `m2-student-frontend/student-lesson-view/` | M2-K05, M2-K06, M2-K07, M2-K08 | Lesson view UI, outline sidebar, Ask a Doubt, playback controls |
| M2 | `m2-student-frontend/testing-and-docs/` | M2-K09, M2-K10 | Student flow test, frontend setup + navigation guide |
| M3 | `m3-hologram-hardware/assembly-and-safety/` | M3-K01, M3-K02, M3-K10 | Unbox/assemble 42-inch fan, rotation + SD card test, hardware safety checklist |
| M3 | `m3-hologram-hardware/calibration-and-audio/` | M3-K03, M3-K04, M3-K05 | Calibration test pattern, classroom speaker, viewing angle + lighting |
| M3 | `m3-hologram-hardware/status-and-stability-tests/` | M3-K06, M3-K07, M3-K09 | Device ping check, 15-minute stability, Wi-Fi recovery |
| M3 | `m3-hologram-hardware/evidence/` | M3-K08 | Photo/video evidence of teacher on hologram |
| M4 | `m4-event-logging/camera-and-events-table/` | M4-K01, M4-K02 | Mount webcam/mic, classroom_events table |
| M4 | `m4-event-logging/events-api/` | M4-K03, M4-K04, M4-K05 | POST /api/events, GET /api/events/live, insertion-rate test |
| M4 | `m4-event-logging/reports-queries/` | M4-K06, M4-K07 | Session summary aggregator query, verify Reports tables |
| M4 | `m4-event-logging/evidence-and-cleanup/` | M4-K08, M4-K09 | Snapshots as audit evidence, test data cleanup + indexes |
| M5 | `m5-doubt-solving/llm-prompt-and-api/` | M5-K01, M5-K02, M5-K06 | Contextual LLM prompt, /api/doubt/ask, <3s optimization |
| M5 | `m5-doubt-solving/doubt-storage-and-reports/` | M5-K03, M5-K05 | student_doubts storage, Teacher Reports display |
| M5 | `m5-doubt-solving/followup-context/` | M5-K04 | Ask Another follow-up with topic context |
| M5 | `m5-doubt-solving/db-stress-and-backup/` | M5-K07 | DB stress test, backup/restore |
| M5 | `m5-doubt-solving/report-chapters-and-demo/` | M5-K08, M5-K09, M5-K10 | DB/hardware/doubt chapters, PPT, backup demo videos, sign-off |
