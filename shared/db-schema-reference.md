# DB schema reference

Tables (SDD): users, courses, lessons, questions, classroom_events.
Final DDL lives in `karthikeyan/m1-database/ddl-scripts/`.

## Classroom monitoring (M2-G06)

`backend/app/models/monitoring.py`; `db/base.py` creates missing tables at the start.

| Table | Content | Difference from the SDD |
|---|---|---|
| `classroom_sessions` | teacher, course, lesson (optional), source (camera or demo), start, last sign of life, end, most students in view | new: SRS FR-13 and FR-18 need a session |
| `classroom_events` (TB-05) | `session_id`, `event_type`, `event_time`, `confidence`, `details` | `session_id` in place of `lesson_id`, as in task M4-K02; the lesson is in the session |
| `questions` (TB-04) | lesson, student, question, answer, time | plus `session_id`; filled by `POST /api/doubt/ask`; `session_id` is null outside a monitored class, `answer_text` is null when the AI could not answer |
| `device_status` (M2-P06) | one row per device kind: working, detail, time of the check, who reported it | new |

All times are stored in UTC and are sent with their zone.
