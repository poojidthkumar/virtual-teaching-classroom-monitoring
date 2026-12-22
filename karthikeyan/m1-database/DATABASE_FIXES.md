# Module 1 database fixes (review round 2)

Branch: `fix/karthikeyan-m1-database-review`. Only files inside `karthikeyan/` were changed.
This list adds to `integration-fixes/FIXES.md` (the first 11 fixes). Every fix below was tested on a separate test database (see `DATABASE_REVIEW_REPORT.md`).

| # | Problem | Root cause | File | Fix |
|---|---|---|---|---|
| 12 | Running the create-database script a second time deleted all tables and data (tested: 0 tables left) | The script started with `DROP DATABASE IF EXISTS` | `ddl-scripts/M1-K02_01_create_database.sql` | Now uses `CREATE DATABASE IF NOT EXISTS`. The old behaviour moved to `ddl-scripts/M1-K02_00_reset_database_DESTRUCTIVE.sql`, which is not part of the normal run order |
| 13 | Second run of the index script failed with `ERROR 1061 Duplicate key name 'idx_users_role'` | MySQL has no `CREATE INDEX IF NOT EXISTS` | `queries-and-indexes/M1-K05_03_create_indexes.sql` | Each index is created only if `information_schema.STATISTICS` shows it is missing |
| 14 | Second run of the user/course seed failed with `ERROR 1062 Duplicate entry 'admin@learnx.com'` | Plain `INSERT` with UNIQUE email and course_code | `seed-data/M1-K04_01_seed_users_courses.sql` | `ON DUPLICATE KEY UPDATE <key> = <key>` (does nothing when the row exists) |
| 15 | Second run of the topic/lesson/approval seed failed with `ERROR 1062 Duplicate entry '1-Python Introduction'`; lessons have no unique key, so a partial run could add duplicate lessons | Plain `INSERT` | `seed-data/M1-K04_02_seed_topics_lessons_approvals.sql` | Topics and approvals use `ON DUPLICATE KEY` no-op; lessons use `INSERT ... SELECT ... WHERE NOT EXISTS` |
| 16 | K07 Test 6 and Test 7 could never return anything but 0, even if the student query leaked a draft | They checked the `status` column of a subquery that was already filtered to APPROVED | `queries-and-indexes/M1-K07_student_fetch_tests.sql` | They now re-check each visible lesson against the real `approval_status` table. With a deliberately wrong (leaky) student query they return 2 and 1; with the correct query they return 0 and 0 |
| 17 | Full ER diagram: `coarhee_id` typo and "No. of Tables: 12" (the diagram has 14 tables) | Typing mistakes in the diagram | `er-diagram/LearnX-ER-full-design.png` | Changed to `course_id` and `14` (pixel edit of the PNG, not re-drawn in draw.io) |
| 18 | `DATA_DICTIONARY.md` did not mention the `topics` unique constraint `uq_course_topic` or the two indexes from K05 | Documentation was written before the indexes and did not list constraints | `backup-and-data-dictionary/DATA_DICTIONARY.md` | Added "Unique constraints" and "Indexes added in M1-K05" sections |
| 19 | README said the create script drops the database, and showed a backup command without `--databases` (the dump has no `CREATE DATABASE`/`USE`, so a restore can land in the wrong database) | Outdated text | `README.md` | Updated; added tested backup and restore commands |

## Not changed (decision for you)

- `backup-and-data-dictionary/backup_2026-12-16_old_nexus_data.sql` is already committed on `develop`. It holds old NEXUS data only (placeholder hashes, no real secrets). It is a MySQL 8 dump with `DROP TABLE` lines and no `USE`. I left it because you may need it as history. If you do not need it, remove it with `git rm`.
- `TASK_STATUS.md` is unchanged: there is no `evidence/` folder or screenshot in the repo yet, so nothing can move beyond **Under Review**, and **Done on** stays empty until you take the screenshots.
- The small `README.md` checklists inside each folder are still unticked, because no evidence exists yet.
