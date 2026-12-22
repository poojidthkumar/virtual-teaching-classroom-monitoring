-- ==========================================
-- LearnX - M1-K04
-- SAMPLE TOPICS, LESSONS & APPROVAL STATUS
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- Safe to run many times: topics and approvals use ON DUPLICATE KEY (no-op),
-- lessons use INSERT ... SELECT ... WHERE NOT EXISTS, so nothing is duplicated.
-- Moved from TASK-03. Fix: ids are looked up by course_code and email
-- instead of hard-coded numbers, so the file works on any fresh database.

USE virtual_ai_teacher;

SET @py  = (SELECT course_id FROM courses WHERE course_code = 'LX-PY01');
SET @db  = (SELECT course_id FROM courses WHERE course_code = 'LX-DB01');
SET @arun  = (SELECT user_id FROM users WHERE email = 'arun@learnx.com');
SET @priya = (SELECT user_id FROM users WHERE email = 'priya@learnx.com');

-- 1. TOPICS (unique key: course_id + topic_name)
INSERT INTO topics
(course_id, unit_name, topic_name, description, learning_objectives)
VALUES
(@py, 'Unit 1', 'Python Introduction',
 'Introduction to Python programming',
 'Understand Python basics and syntax'),

(@py, 'Unit 1', 'Python Variables',
 'Variables and data types in Python',
 'Use variables, numbers and strings'),

(@db, 'Unit 1', 'SQL Introduction',
 'Introduction to database management',
 'Understand SQL commands and databases')
ON DUPLICATE KEY UPDATE topic_id = topic_id;

-- 2. LESSONS (lessons has no unique key, so check with NOT EXISTS)
INSERT INTO lessons
(topic_id, lesson_title, lesson_content, learning_objectives, generated_by)
SELECT t.topic_id, 'Introduction to Python',
 'Python is a high-level programming language.',
 'Learn Python fundamentals', @arun
FROM topics t
WHERE t.course_id = @py AND t.topic_name = 'Python Introduction'
  AND NOT EXISTS (SELECT 1 FROM lessons l
                  WHERE l.topic_id = t.topic_id AND l.lesson_title = 'Introduction to Python');

INSERT INTO lessons
(topic_id, lesson_title, lesson_content, learning_objectives, generated_by)
SELECT t.topic_id, 'Variables in Python',
 'A variable stores a value that the program can change.',
 'Declare and use variables', @arun
FROM topics t
WHERE t.course_id = @py AND t.topic_name = 'Python Variables'
  AND NOT EXISTS (SELECT 1 FROM lessons l
                  WHERE l.topic_id = t.topic_id AND l.lesson_title = 'Variables in Python');

INSERT INTO lessons
(topic_id, lesson_title, lesson_content, learning_objectives, generated_by)
SELECT t.topic_id, 'Introduction to SQL',
 'SQL is used to manage relational databases.',
 'Learn SQL fundamentals', @priya
FROM topics t
WHERE t.course_id = @db AND t.topic_name = 'SQL Introduction'
  AND NOT EXISTS (SELECT 1 FROM lessons l
                  WHERE l.topic_id = t.topic_id AND l.lesson_title = 'Introduction to SQL');

-- 3. APPROVAL STATUS (one approved, one pending, one draft)
-- Unique key: lesson_id. An existing approval record is kept as it is.
-- Each lesson is looked up by course and topic, so lessons with the same
-- title left by older seed runs cannot make the subquery return more than one row.
INSERT INTO approval_status
(lesson_id, teacher_id, status, feedback, approved_at)
VALUES
((SELECT MIN(l.lesson_id) FROM lessons l JOIN topics t ON t.topic_id = l.topic_id
  WHERE t.course_id = @py AND t.topic_name = 'Python Introduction'
    AND l.lesson_title = 'Introduction to Python'),
 @arun, 'APPROVED', 'Lesson approved', NOW()),

((SELECT MIN(l.lesson_id) FROM lessons l JOIN topics t ON t.topic_id = l.topic_id
  WHERE t.course_id = @py AND t.topic_name = 'Python Variables'
    AND l.lesson_title = 'Variables in Python'),
 @arun, 'PENDING', 'Waiting for teacher review', NULL),

((SELECT MIN(l.lesson_id) FROM lessons l JOIN topics t ON t.topic_id = l.topic_id
  WHERE t.course_id = @db AND t.topic_name = 'SQL Introduction'
    AND l.lesson_title = 'Introduction to SQL'),
 @priya, 'DRAFT', 'Generated, not yet submitted', NULL)
ON DUPLICATE KEY UPDATE approval_id = approval_id;

-- 4. VERIFY
SELECT
    l.lesson_id,
    l.lesson_title,
    t.topic_name,
    c.course_name,
    u.full_name AS teacher_name,
    a.status AS approval_status
FROM lessons l
JOIN topics t ON l.topic_id = t.topic_id
JOIN courses c ON t.course_id = c.course_id
LEFT JOIN approval_status a ON l.lesson_id = a.lesson_id
LEFT JOIN users u ON a.teacher_id = u.user_id;

-- ==========================================
-- LearnX M1-K04 SAMPLE LESSONS COMPLETED
-- ==========================================
