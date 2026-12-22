# Module 1 database review report

Reviewed: `karthikeyan/` on `develop` (all 13 SQL scripts, 6 markdown files, 2 ER diagrams, backup file, TASK_STATUS.md).

## How testing was done

- Server: MariaDB 10.11.14 (MySQL-compatible) in a temporary sandbox. **MySQL 8.0 and MySQL Workbench were not available, so nothing was run on them.**
- The original name `virtual_ai_teacher` was replaced by `learnx_test` in temporary copies of the scripts. The real project database was never touched.
- Order used: K02_01, K02_02, K03, K04_01, K04_02, K05_01 to K05_04, K06, K07, K08, K09.

## Tests actually performed

| Test | Original scripts | Fixed scripts |
|---|---|---|
| All 13 scripts, fresh database, correct order | Passed, 0 errors | Passed, 0 errors |
| Row counts after first run | 1 ADMIN, 3 TEACHER, 5 STUDENT, 5 courses, 6 foreign keys, lessons APPROVED 1 / PENDING 1 / DRAFT 1 | Same |
| K06 query 3 | Python Programming: approved 1, pending 1; Database Management System: total 1 | Same |
| K07 Test 5 / 6 / 7 | 1 / 0 / 0 | 1 / 0 / 0 |
| K09 duplicate course code check and status counts | 0 rows; APPROVED 1, PENDING 1, DRAFT 1 | Same |
| EXPLAIN on `role = 'TEACHER'` | Uses `idx_users_role` | Same |
| Run K02_02 and K03 a second time | Passed | Passed |
| Run both seed files a second time | **Failed** (ERROR 1062, duplicate entry) | Passed, counts unchanged |
| Run K05_03 a second time | **Failed** (ERROR 1061, duplicate key name) | Passed (index skipped) |
| Run K02_01 a second time with data present | **All tables deleted** (0 left) | Data kept |
| Full run of all 13 scripts three times in a row | Not possible (fails) | 0 scripts failed in each round, counts stayed users 9, courses 5, topics 3, lessons 3, approvals 3, indexes 2 |
| K07 negative control: leaky student query (LEFT JOIN, no status filter) | Tests stayed 0 | Tests returned 2 and 1 (they can now catch a leak) |
| Seed password hash vs `LearnX@123` (Python bcrypt) | Matches | Same hash |
| Dictionary vs live schema, 36 columns | Names, nullability and types match (only MariaDB prints `int(11)` where MySQL 8 prints `int`) | Same; unique constraints and indexes now documented |
| `mysqldump --databases` backup, drop database, restore | n/a | Passed: users 9 before and after, 6 foreign keys back, dump contains `CREATE DATABASE` and `USE` |
| Old committed backup restored into a separate empty test database | Failed on MariaDB (it is a MySQL 8 dump) | Unchanged file |

## Tests not performed, and why

- Anything on MySQL 8.0 or in MySQL Workbench: not available here. The old backup may restore fine on MySQL 8; that was not checked.
- Screenshots (14 of them): they must come from your own Workbench. None exist in the repo yet.
- Opening the PNG in draw.io or Canva: only checked by viewing the edited image.
- GitHub push and Pull Request: this chat has read-only access to the public repository and no credentials (see "GitHub" below).

## Issues found

See `DATABASE_FIXES.md` rows 12 to 19 for root cause, file and fix of each one. Short list: destructive `DROP DATABASE`; index script not re-runnable; two seed scripts not re-runnable; weak K07 tests; ER typo and table count; dictionary missing constraints and indexes; README and backup command out of date.

## Checked and found correct

- Database name `virtual_ai_teacher` is used in every script and in the docs. `nexus_db` and `NEXUS` remain only inside comments describing old fixes and inside the old backup.
- All 6 foreign keys exist with the delete rules the guide explains (RESTRICT, CASCADE, SET NULL).
- The guide's counts are right: 13 SQL files and 14 screenshots.
- No passwords, tokens or keys in `karthikeyan/`. The seed file contains a bcrypt hash of the demo password, which the guide already documents.

## Design notes (not changed)

- `approval_status.teacher_id` is not forced to be a user with role TEACHER. MySQL cannot check that with a plain foreign key. The application should check it.
- The tests in K07 check a copy of the student query written in SQL. The real backend query must be tested again in Module 2.

## GitHub

- Cloning the public repository worked (read access).
- Pushing failed: no credentials and no GitHub CLI exist in this chat (`could not read Username for 'https://github.com'`). So no branch, commit or Pull Request exists on GitHub, and no URL for them exists.
- The commits are on a local branch `fix/karthikeyan-m1-database-review`, delivered to you as a patch file.

## Remaining tasks (yours)

1. Apply the patch and push the branch (steps in the chat reply).
2. Run all scripts in MySQL Workbench on MySQL 8 and take the 14 screenshots into `karthikeyan/m1-database/evidence/`.
3. Fill **Done on** and **Evidence** in `TASK_STATUS.md` after the screenshots exist. Keep **Under Review**.
4. Open the Pull Request into `develop`, reviewer Poojidth.
5. Decide whether to remove the old backup file from the repository.
