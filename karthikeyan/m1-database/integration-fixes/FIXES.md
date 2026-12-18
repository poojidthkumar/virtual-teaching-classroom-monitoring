# Module 1 database fixes (M1-K09)

| # | Problem | File | Fix |
|---|---|---|---|
| 1 | Task-01 and TASK-02/03 used the same database. Task-01 created `users` (with `username`) and `lessons` (without `topic_id`), so `CREATE TABLE IF NOT EXISTS` skipped the new tables and the inserts failed | Task-01, TASK-02, TASK-03 | Task-01 moved to `ddl-scripts/archive/`. New `M1-K02_01_create_database.sql` starts from a clean database |
| 2 | TASK-02 and TASK-04 both inserted `admin@...` and the same course codes, so the seed file failed with duplicate-key errors (the 16-12 backup shows only 2 courses) | TASK-02, TASK-04 | Sample rows removed from the DDL file; all seed data is in `seed-data/` |
| 3 | TASK-03 inserted topics and lessons with hard-coded ids (1, 2) | TASK-03 | Moved to `seed-data/M1-K04_02_...`, ids looked up by `course_code` and email |
| 4 | Seed passwords were placeholders (`DEMO_HASH_...`), so no seed user could log in | TASK-04 | Real bcrypt hash for `LearnX@123` |
| 5 | K05 only checked indexes and created none | TASK-05 files | `M1-K05_03_create_indexes.sql` adds indexes on `users.role` and `approval_status.status` |
| 6 | Test 6 ("expected 0") counted every unapproved lesson in the database, so it returned 2 | Task-07 | Now checks the student query result; returns 0 |
| 7 | Test 7 used `approval_id IS NULL AND status = 'APPROVED'`, which can never be true | Task-07 | Now counts lessons without an approval record inside the student query result |
| 8 | Data dictionary and FK checks filtered `TABLE_SCHEMA = 'nexus_db'`, which does not exist, so they returned nothing | Task-08, Task-09 | Changed to `virtual_ai_teacher` |
| 9 | No written data dictionary | Task-08 | `backup-and-data-dictionary/DATA_DICTIONARY.md` |
| 10 | ER diagram showed 14 tables (says 12) while Module 1 builds 5, with different names (`approvals` vs `approval_status`, `role_id` vs `role`) and typo `coarhee_id` | ER diagram | Added `LearnX-ER-module1-implemented.png` that matches the SQL. The full design diagram is kept for later modules and still needs its typo and table count fixed |
| 11 | Project name NEXUS in comments, emails (`@nexus.com`) and course codes (`NEXUS-PY01`) | All | Renamed to LearnX (`@learnx.com`, `LX-PY01`) as decided by the guide |

All 13 scripts were run in order on a fresh MySQL-compatible server (MariaDB) without errors.
