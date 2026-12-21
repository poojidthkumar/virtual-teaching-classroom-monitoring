# M1 - Syllabus Analysis, AI Lesson Generation & Teacher Approval

Owner: **Karthikeyan G** | Database: `virtual_ai_teacher` (MySQL 8)

| Folder | Task IDs | What is here |
|---|---|---|
| `er-diagram/` | M1-K01 | `LearnX-ER-module1-implemented.png` (the 5 tables built in Module 1), `LearnX-ER-full-design.png` (full 14-table design for later modules) |
| `ddl-scripts/` | M1-K02, M1-K03 | Create database, users and courses, topics, lessons and approval_status. `archive/` holds the first draft (do not run) |
| `seed-data/` | M1-K04 | Admin, 3 teachers, 5 students, 5 courses, sample topics, lessons and approvals |
| `queries-and-indexes/` | M1-K05, M1-K06, M1-K07 | FK and index checks, new indexes, EXPLAIN tests, Approved vs Pending queries, student draft-hidden tests |
| `backup-and-data-dictionary/` | M1-K08 | Data dictionary queries, `DATA_DICTIONARY.md`, old backup (16-12) |
| `integration-fixes/` | M1-K09 | Integration checks and `FIXES.md` (all bugs fixed in Module 1) |

## Run order (fresh database)

Run in MySQL Workbench or the `mysql` client, from this folder:

```sql
SOURCE ddl-scripts/M1-K02_01_create_database.sql;
SOURCE ddl-scripts/M1-K02_02_users_courses.sql;
SOURCE ddl-scripts/M1-K03_topics_lessons_approval.sql;
SOURCE seed-data/M1-K04_01_seed_users_courses.sql;
SOURCE seed-data/M1-K04_02_seed_topics_lessons_approvals.sql;
SOURCE queries-and-indexes/M1-K05_01_foreign_key_check.sql;
SOURCE queries-and-indexes/M1-K05_02_index_check.sql;
SOURCE queries-and-indexes/M1-K05_03_create_indexes.sql;
SOURCE queries-and-indexes/M1-K05_04_explain_performance.sql;
SOURCE queries-and-indexes/M1-K06_approved_vs_pending.sql;
SOURCE queries-and-indexes/M1-K07_student_fetch_tests.sql;
SOURCE backup-and-data-dictionary/M1-K08_data_dictionary_queries.sql;
SOURCE integration-fixes/M1-K09_integration_checks.sql;
```

All scripts above are safe to run more than once: `M1-K02_01_create_database.sql` only creates the database if it is missing, the seed files skip rows that already exist, and `M1-K05_03_create_indexes.sql` skips indexes that already exist.

To wipe everything and start clean on purpose, use `ddl-scripts/M1-K02_00_reset_database_DESTRUCTIVE.sql` (it deletes all data, so take a backup first). Never run it as part of the normal order.

Expected results: 1 admin, 3 teachers, 5 students, 5 courses; 3 lessons (1 APPROVED, 1 PENDING, 1 DRAFT). In M1-K07, Test 5 returns 1, Tests 6 and 7 return 0.

Seed login password for every user: `LearnX@123` (bcrypt hash, demo only).

## Backup and restore

Backup (the `--databases` option stores the database name, so the restore goes to the right place):

```
mysqldump -u root -p --databases virtual_ai_teacher --single-transaction --routines > backup-and-data-dictionary/backup_learnx.sql
```

Restore (creates `virtual_ai_teacher` if it is missing, then loads the tables and data):

```
mysql -u root -p < backup-and-data-dictionary/backup_learnx.sql
```

`backup_2026-12-16_old_nexus_data.sql` is an old dump of the first NEXUS-named data (a MySQL 8 dump with no `CREATE DATABASE` or `USE` line and `DROP TABLE` statements). Do not restore it into `virtual_ai_teacher`.

## Tested on

The scripts were tested on MariaDB 10.11 (MySQL-compatible) in a separate test database. They were not run on MySQL 8.0 itself. See `DATABASE_REVIEW_REPORT.md`.
