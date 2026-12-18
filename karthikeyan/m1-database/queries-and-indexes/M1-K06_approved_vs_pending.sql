
-- ==================================================
-- LearnX - M1-K06
-- APPROVED VS PENDING LESSONS PER COURSE
-- DEVELOPER: KARTHIKEYAN G
-- DATABASE: virtual_ai_teacher
-- ==================================================

USE virtual_ai_teacher;

-- ==================================================
-- QUERY 1: DISPLAY ALL APPROVED LESSONS
-- COURSE-WISE
-- ==================================================

SELECT
    c.course_id,
    c.course_name,
    l.lesson_id,
    l.lesson_title,
    t.topic_name,
    a.status
FROM courses c
JOIN topics t
    ON c.course_id = t.course_id
JOIN lessons l
    ON t.topic_id = l.topic_id
JOIN approval_status a
    ON l.lesson_id = a.lesson_id
WHERE a.status = 'APPROVED'
ORDER BY c.course_name;

-- ==================================================
-- QUERY 2: DISPLAY ALL PENDING LESSONS
-- COURSE-WISE
-- ==================================================

SELECT
    c.course_id,
    c.course_name,
    l.lesson_id,
    l.lesson_title,
    t.topic_name,
    a.status
FROM courses c
JOIN topics t
    ON c.course_id = t.course_id
JOIN lessons l
    ON t.topic_id = l.topic_id
JOIN approval_status a
    ON l.lesson_id = a.lesson_id
WHERE a.status = 'PENDING'
ORDER BY c.course_name;

-- ==================================================
-- QUERY 3: APPROVED AND PENDING COUNT
-- FOR EACH COURSE
-- ==================================================

SELECT
    c.course_id,
    c.course_name,

    COUNT(
        CASE WHEN a.status = 'APPROVED'
        THEN l.lesson_id END
    ) AS approved_lessons,

    COUNT(
        CASE WHEN a.status = 'PENDING'
        THEN l.lesson_id END
    ) AS pending_lessons,

    COUNT(
        CASE WHEN a.status = 'REJECTED'
        THEN l.lesson_id END
    ) AS rejected_lessons,

    COUNT(l.lesson_id) AS total_lessons

FROM courses c

LEFT JOIN topics t
    ON c.course_id = t.course_id

LEFT JOIN lessons l
    ON t.topic_id = l.topic_id

LEFT JOIN approval_status a
    ON l.lesson_id = a.lesson_id

GROUP BY c.course_id, c.course_name
ORDER BY c.course_name;

-- ==================================================
-- QUERY 4: DISPLAY LESSONS WITH TEACHER DETAILS
-- ==================================================

SELECT
    c.course_name,
    t.topic_name,
    l.lesson_title,
    u.full_name AS teacher_name,
    a.status AS approval_status,
    a.feedback,
    a.updated_at
FROM courses c
JOIN topics t
    ON c.course_id = t.course_id
JOIN lessons l
    ON t.topic_id = l.topic_id
JOIN approval_status a
    ON l.lesson_id = a.lesson_id
JOIN users u
    ON a.teacher_id = u.user_id
ORDER BY c.course_name, l.lesson_title;

-- ==================================================
-- QUERY 5: FILTER LESSONS BY COURSE CODE
-- CHANGE COURSE CODE AS REQUIRED
-- ==================================================

SELECT
    c.course_name,
    c.course_code,
    l.lesson_title,
    a.status
FROM courses c
JOIN topics t
    ON c.course_id = t.course_id
JOIN lessons l
    ON t.topic_id = l.topic_id
JOIN approval_status a
    ON l.lesson_id = a.lesson_id
WHERE c.course_code = 'LX-PY01'
ORDER BY l.lesson_title;

-- ==================================================
-- QUERY 6: DISPLAY ALL LESSONS
-- INCLUDING LESSONS WITHOUT APPROVAL RECORDS
-- ==================================================

SELECT
    c.course_name,
    l.lesson_title,
    COALESCE(a.status, 'NOT SUBMITTED') AS status
FROM courses c
JOIN topics t
    ON c.course_id = t.course_id
JOIN lessons l
    ON t.topic_id = l.topic_id
LEFT JOIN approval_status a
    ON l.lesson_id = a.lesson_id
ORDER BY c.course_name;

-- ==================================================
-- LearnX M1-K06 COMPLETED
-- ==================================================
