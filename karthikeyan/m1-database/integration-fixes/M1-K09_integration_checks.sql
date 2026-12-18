-- ==========================================
-- LearnX - M1-K09
-- MODULE 1 INTEGRATION CHECKS
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- Fix: FK check now uses virtual_ai_teacher (was nexus_db).

USE virtual_ai_teacher;

-- 1. Check all tables
SHOW TABLES;

-- 2. Check foreign-key relationships
SELECT
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'virtual_ai_teacher'
  AND REFERENCED_TABLE_NAME IS NOT NULL
ORDER BY TABLE_NAME;

-- 3. Check duplicate course codes
SELECT course_code, COUNT(*) AS total
FROM courses
GROUP BY course_code
HAVING COUNT(*) > 1;

-- 4. Check lessons without valid approval records
SELECT
    l.lesson_id,
    l.lesson_title,
    a.status
FROM lessons l
LEFT JOIN approval_status a
    ON l.lesson_id = a.lesson_id
WHERE a.approval_id IS NULL;

-- 5. Check invalid teacher references
SELECT
    a.approval_id,
    a.teacher_id
FROM approval_status a
LEFT JOIN users u
    ON a.teacher_id = u.user_id
WHERE u.user_id IS NULL;

-- 6. Check student-visible approved lessons
SELECT
    c.course_name,
    t.unit_name,
    t.topic_name,
    l.lesson_title,
    a.status
FROM courses c
JOIN topics t ON c.course_id = t.course_id
JOIN lessons l ON t.topic_id = l.topic_id
JOIN approval_status a ON l.lesson_id = a.lesson_id
WHERE a.status = 'APPROVED'
ORDER BY c.course_name, l.lesson_id;

-- 7. Check lesson approval status counts
SELECT
    status,
    COUNT(*) AS total_lessons
FROM approval_status
GROUP BY status;
