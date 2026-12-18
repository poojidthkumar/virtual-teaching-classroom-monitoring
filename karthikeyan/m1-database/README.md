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

`M1-K02_01_create_database.sql` drops and recreates `virtual_ai_teacher`, so take a backup first if the database has data you need.

Expected results: 1 admin, 3 teachers, 5 students, 5 courses; 3 lessons (1 APPROVED, 1 PENDING, 1 DRAFT). In M1-K07, Test 5 returns 1, Tests 6 and 7 return 0.

Seed login password for every user: `LearnX@123` (bcrypt hash, demo only).

## Backup

After running the scripts:

```
mysqldump -u root -p virtual_ai_teacher > backup-and-data-dictionary/backup_learnx.sql
```
