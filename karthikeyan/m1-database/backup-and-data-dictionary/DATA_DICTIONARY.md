# LearnX Database Dictionary (M1-K08)

Database: `virtual_ai_teacher` (MySQL 8, InnoDB, utf8mb4). Generated from the live schema after running the Module 1 scripts in order.

## users

Every person who logs in (admin, teacher, student).

| Column | Type | Null | Default | Key | Notes |
|---|---|---|---|---|---|
| `user_id` | int | NO | - | PK | auto_increment |
| `full_name` | varchar(100) | NO | - | - | - |
| `email` | varchar(150) | NO | - | Unique | - |
| `password_hash` | varchar(255) | NO | - | - | - |
| `role` | enum('ADMIN','TEACHER','STUDENT') | NO | 'STUDENT' | Index | - |
| `is_active` | tinyint(1) | NO | 1 | - | - |
| `created_at` | timestamp | YES | CURRENT_TIMESTAMP | - | - |

## courses

A course created by a teacher.

| Column | Type | Null | Default | Key | Notes |
|---|---|---|---|---|---|
| `course_id` | int | NO | - | PK | auto_increment |
| `course_name` | varchar(150) | NO | - | - | - |
| `course_code` | varchar(30) | NO | - | Unique | - |
| `description` | text | YES | NULL | - | - |
| `created_by` | int | NO | - | Index | FK to users.user_id |
| `created_at` | timestamp | YES | CURRENT_TIMESTAMP | - | - |

## topics

Unit-wise topics of a course, from the parsed syllabus.

| Column | Type | Null | Default | Key | Notes |
|---|---|---|---|---|---|
| `topic_id` | int | NO | - | PK | auto_increment |
| `course_id` | int | NO | - | Index | FK to courses.course_id |
| `unit_name` | varchar(150) | NO | - | - | - |
| `topic_name` | varchar(200) | NO | - | - | - |
| `description` | text | YES | NULL | - | - |
| `learning_objectives` | text | YES | NULL | - | - |
| `created_at` | timestamp | YES | CURRENT_TIMESTAMP | - | - |

## lessons

AI-generated or teacher-written lesson for one topic.

| Column | Type | Null | Default | Key | Notes |
|---|---|---|---|---|---|
| `lesson_id` | int | NO | - | PK | auto_increment |
| `topic_id` | int | NO | - | Index | FK to topics.topic_id |
| `lesson_title` | varchar(200) | NO | - | - | - |
| `lesson_content` | longtext | YES | NULL | - | - |
| `learning_objectives` | text | YES | NULL | - | - |
| `generated_by` | int | YES | NULL | Index | FK to users.user_id |
| `created_at` | timestamp | YES | CURRENT_TIMESTAMP | - | - |
| `updated_at` | timestamp | YES | CURRENT_TIMESTAMP | - | on update CURRENT_TIMESTAMP |

## approval_status

Teacher review state of one lesson. Students see only APPROVED lessons.

| Column | Type | Null | Default | Key | Notes |
|---|---|---|---|---|---|
| `approval_id` | int | NO | - | PK | auto_increment |
| `lesson_id` | int | NO | - | Unique | FK to lessons.lesson_id |
| `teacher_id` | int | NO | - | Index | FK to users.user_id |
| `status` | enum('DRAFT','PENDING','APPROVED','REJECTED') | NO | 'DRAFT' | Index | - |
| `feedback` | text | YES | NULL | - | - |
| `approved_at` | timestamp | YES | NULL | - | - |
| `created_at` | timestamp | YES | CURRENT_TIMESTAMP | - | - |
| `updated_at` | timestamp | YES | CURRENT_TIMESTAMP | - | on update CURRENT_TIMESTAMP |

## Relationships

- users 1 : N courses (`courses.created_by`)
- courses 1 : N topics (`topics.course_id`, cascade delete)
- topics 1 : N lessons (`lessons.topic_id`, cascade delete)
- lessons 1 : 1 approval_status (`approval_status.lesson_id`, unique, cascade delete)
- users 1 : N approval_status (`approval_status.teacher_id`, reviewing teacher)
- users 1 : N lessons (`lessons.generated_by`, set null on delete)
