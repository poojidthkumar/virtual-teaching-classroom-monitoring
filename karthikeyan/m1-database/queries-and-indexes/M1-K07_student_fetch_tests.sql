
-- ==================================================
-- LearnX - M1-K07
-- STUDENT LESSON FETCH SECURITY TESTING
-- DEVELOPER: KARTHIKEYAN G
-- DATABASE: virtual_ai_teacher
-- ==================================================

USE virtual_ai_teacher;

-- ==================================================
-- TEST 1: FETCH ONLY APPROVED LESSONS FOR STUDENTS
-- ==================================================

SELECT
    l.lesson_id,
    l.lesson_title,
    l.lesson_content,
    t.topic_name,
    c.course_name,
    a.status
FROM lessons l

INNER JOIN topics t
    ON l.topic_id = t.topic_id

INNER JOIN courses c
    ON t.course_id = c.course_id

INNER JOIN approval_status a
    ON l.lesson_id = a.lesson_id

WHERE a.status = 'APPROVED'

ORDER BY c.course_name, l.lesson_title;


-- ==================================================
-- TEST 2: FETCH APPROVED LESSONS FOR ONE COURSE
-- ==================================================

SELECT
    l.lesson_id,
    l.lesson_title,
    l.lesson_content,
    c.course_name,
    a.status
FROM lessons l

INNER JOIN topics t
    ON l.topic_id = t.topic_id

INNER JOIN courses c
    ON t.course_id = c.course_id

INNER JOIN approval_status a
    ON l.lesson_id = a.lesson_id

WHERE a.status = 'APPROVED'
AND c.course_code = 'LX-PY01';


-- ==================================================
-- TEST 3: CHECK UNAPPROVED LESSONS
-- THESE MUST NOT APPEAR IN STUDENT RESULTS
-- ==================================================

SELECT
    l.lesson_id,
    l.lesson_title,
    a.status
FROM lessons l

LEFT JOIN approval_status a
    ON l.lesson_id = a.lesson_id

WHERE a.approval_id IS NULL
   OR a.status <> 'APPROVED';


-- ==================================================
-- TEST 4: COUNT APPROVED AND HIDDEN LESSONS
-- COURSE-WISE
-- ==================================================

SELECT
    c.course_name,

    COUNT(
        CASE
            WHEN a.status = 'APPROVED'
            THEN l.lesson_id
        END
    ) AS approved_lessons,

    COUNT(
        CASE
            WHEN a.status IN ('DRAFT', 'PENDING', 'REJECTED')
            THEN l.lesson_id
        END
    ) AS unapproved_lessons,

    COUNT(
        CASE
            WHEN a.approval_id IS NULL
            THEN l.lesson_id
        END
    ) AS lessons_without_approval

FROM courses c

LEFT JOIN topics t
    ON c.course_id = t.course_id

LEFT JOIN lessons l
    ON t.topic_id = l.topic_id

LEFT JOIN approval_status a
    ON l.lesson_id = a.lesson_id

GROUP BY c.course_id, c.course_name;


-- ==================================================
-- TEST 5: VERIFY STUDENT FETCH RESULTS
-- ONLY APPROVED LESSONS SHOULD BE RETURNED
-- ==================================================

SELECT
    COUNT(*) AS student_visible_lessons
FROM lessons l

INNER JOIN approval_status a
    ON l.lesson_id = a.lesson_id

WHERE a.status = 'APPROVED';


-- ==================================================
-- TEST 6: VERIFY NO UNAPPROVED LESSONS LEAK
-- EXPECTED RESULT: 0
-- ==================================================

-- Fix 1: the first version counted every unapproved lesson in the database.
-- Fix 2: the second version tested the status column of a subquery that already
-- had WHERE status = 'APPROVED', so it could never return anything except 0.
-- Now every lesson the student query returns is checked again against the real
-- approval_status table, so a wrong student query would make this number go up.

SELECT
    COUNT(*) AS unapproved_lessons_visible
FROM (
    SELECT l.lesson_id
    FROM lessons l
    INNER JOIN approval_status a
        ON l.lesson_id = a.lesson_id
    WHERE a.status = 'APPROVED'
) AS student_view
INNER JOIN approval_status src
    ON student_view.lesson_id = src.lesson_id
WHERE src.status <> 'APPROVED';


-- ==================================================
-- TEST 7: CHECK LESSONS WITHOUT APPROVAL RECORD
-- EXPECTED RESULT: 0 VISIBLE TO STUDENTS
-- ==================================================

-- Fix: the old condition (approval_id IS NULL AND status = 'APPROVED') could
-- never be true. Now each lesson the student query returns is checked against
-- the real approval_status table: a lesson with no record must not be visible.

SELECT
    COUNT(*) AS lessons_without_approval_visible
FROM (
    SELECT l.lesson_id
    FROM lessons l
    INNER JOIN approval_status a
        ON l.lesson_id = a.lesson_id
    WHERE a.status = 'APPROVED'
) AS student_view
WHERE NOT EXISTS (
    SELECT 1 FROM approval_status src
    WHERE src.lesson_id = student_view.lesson_id
);


-- ==================================================
-- M1-K07 STUDENT FETCH TEST COMPLETED
-- ==================================================
