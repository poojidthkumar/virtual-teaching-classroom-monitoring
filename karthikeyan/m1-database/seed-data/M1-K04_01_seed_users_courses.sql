
-- ==========================================
-- LearnX - M1-K04
-- TASK: SQL SEED DATA
-- ==========================================

USE virtual_ai_teacher;

-- Safe to run many times: every INSERT ends with ON DUPLICATE KEY UPDATE <key> = <key>,
-- which does nothing when the row already exists (email / course_code are UNIQUE).
-- Existing rows are never overwritten or duplicated.
-- Fix: real bcrypt hash so seed users can log in.
-- Demo password for every seed user: LearnX@123
SET @demo_hash = '$2b$12$Y2u.HYhyZ7T2yC6Xtqr9UuPXXyVDIS4Q7cA4Q9zRf2cf8RmQVYbRW';

-- ==========================================
-- 1. INSERT ADMIN
-- ==========================================

INSERT INTO users
(full_name, email, password_hash, role, is_active)
VALUES
('LearnX Admin', 'admin@learnx.com',
 @demo_hash, 'ADMIN', TRUE)
ON DUPLICATE KEY UPDATE user_id = user_id;

-- ==========================================
-- 2. INSERT TEACHERS
-- ==========================================

INSERT INTO users
(full_name, email, password_hash, role, is_active)
VALUES
('Arun Kumar', 'arun@learnx.com',
 @demo_hash, 'TEACHER', TRUE),

('Priya Devi', 'priya@learnx.com',
 @demo_hash, 'TEACHER', TRUE),

('Ramesh Kumar', 'ramesh@learnx.com',
 @demo_hash, 'TEACHER', TRUE)
ON DUPLICATE KEY UPDATE user_id = user_id;

-- ==========================================
-- 3. INSERT STUDENTS
-- ==========================================

INSERT INTO users
(full_name, email, password_hash, role, is_active)
VALUES
('Karthikeyan G', 'karthikeyan@learnx.com',
 @demo_hash, 'STUDENT', TRUE),

('Rajesh P', 'rajesh@learnx.com',
 @demo_hash, 'STUDENT', TRUE),

('Nandha Kumar', 'nandha@learnx.com',
 @demo_hash, 'STUDENT', TRUE),

('Girish Nath', 'girish@learnx.com',
 @demo_hash, 'STUDENT', TRUE),

('Student Five', 'student5@learnx.com',
 @demo_hash, 'STUDENT', TRUE)
ON DUPLICATE KEY UPDATE user_id = user_id;

-- ==========================================
-- 4. INSERT COURSES
-- ==========================================

INSERT INTO courses
(course_name, course_code, description, created_by)
VALUES
(
 'Python Programming',
 'LX-PY01',
 'Learn Python programming fundamentals',
 (SELECT user_id FROM users
  WHERE email = 'arun@learnx.com')
),

(
 'Database Management System',
 'LX-DB01',
 'Learn SQL, MySQL and database concepts',
 (SELECT user_id FROM users
  WHERE email = 'priya@learnx.com')
),

(
 'Web Development',
 'LX-WEB01',
 'Learn HTML, CSS, JavaScript and PHP',
 (SELECT user_id FROM users
  WHERE email = 'ramesh@learnx.com')
),

(
 'Cloud Computing',
 'LX-CC01',
 'Introduction to cloud computing',
 (SELECT user_id FROM users
  WHERE email = 'arun@learnx.com')
),

(
 'Computer Networks',
 'LX-CN01',
 'Learn networking fundamentals',
 (SELECT user_id FROM users
  WHERE email = 'priya@learnx.com')
)
ON DUPLICATE KEY UPDATE course_id = course_id;

-- ==========================================
-- 5. VERIFY USERS
-- ==========================================

SELECT
    user_id,
    full_name,
    email,
    role,
    is_active
FROM users
ORDER BY user_id;

-- ==========================================
-- 6. VERIFY TEACHERS
-- ==========================================

SELECT *
FROM users
WHERE role = 'TEACHER';

-- ==========================================
-- 7. VERIFY STUDENTS
-- ==========================================

SELECT *
FROM users
WHERE role = 'STUDENT';

-- ==========================================
-- 8. VERIFY COURSES WITH TEACHERS
-- ==========================================

SELECT
    c.course_id,
    c.course_name,
    c.course_code,
    u.full_name AS teacher_name,
    u.email AS teacher_email
FROM courses c
JOIN users u
    ON c.created_by = u.user_id;

-- ==========================================
-- 9. COUNT RECORDS
-- ==========================================

SELECT role, COUNT(*) AS total_users
FROM users
GROUP BY role;

SELECT COUNT(*) AS total_courses
FROM courses;

-- ==========================================
-- LearnX M1-K04 SEED DATA COMPLETED
-- ==========================================