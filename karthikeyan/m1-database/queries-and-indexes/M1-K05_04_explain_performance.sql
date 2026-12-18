USE virtual_ai_teacher;

-- Test 1: Search teachers
EXPLAIN
SELECT *
FROM users
WHERE role = 'TEACHER';

-- Test 2: Search courses
EXPLAIN
SELECT *
FROM courses
WHERE created_by = 2;

-- Test 3: Search lessons
EXPLAIN
SELECT *
FROM lessons
WHERE topic_id = 1;

-- Test 4: Search pending approvals
EXPLAIN
SELECT *
FROM approval_status
WHERE status = 'PENDING';

-- Test 5: Complete database JOIN
EXPLAIN
SELECT
    u.full_name,
    c.course_name,
    t.topic_name,
    l.lesson_title,
    a.status
FROM users u
JOIN courses c
    ON u.user_id = c.created_by
JOIN topics t
    ON c.course_id = t.course_id
JOIN lessons l
    ON t.topic_id = l.topic_id
LEFT JOIN approval_status a
    ON l.lesson_id = a.lesson_id;