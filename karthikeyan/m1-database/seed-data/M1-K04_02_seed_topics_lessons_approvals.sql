-- ==========================================
-- LearnX - M1-K04
-- SAMPLE TOPICS, LESSONS & APPROVAL STATUS
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- Moved from TASK-03. Fix: ids are looked up by course_code and email
-- instead of hard-coded numbers, so the file works on any fresh database.

USE virtual_ai_teacher;

SET @py  = (SELECT course_id FROM courses WHERE course_code = 'LX-PY01');
SET @db  = (SELECT course_id FROM courses WHERE course_code = 'LX-DB01');
SET @arun  = (SELECT user_id FROM users WHERE email = 'arun@learnx.com');
SET @priya = (SELECT user_id FROM users WHERE email = 'priya@learnx.com');

-- 1. TOPICS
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
 'Understand SQL commands and databases');

-- 2. LESSONS
INSERT INTO lessons
(topic_id, lesson_title, lesson_content, learning_objectives, generated_by)
VALUES
((SELECT topic_id FROM topics WHERE course_id = @py AND topic_name = 'Python Introduction'),
 'Introduction to Python',
 'Python is a high-level programming language.',
 'Learn Python fundamentals', @arun),

((SELECT topic_id FROM topics WHERE course_id = @py AND topic_name = 'Python Variables'),
 'Variables in Python',
 'A variable stores a value that the program can change.',
 'Declare and use variables', @arun),

((SELECT topic_id FROM topics WHERE course_id = @db AND topic_name = 'SQL Introduction'),
 'Introduction to SQL',
 'SQL is used to manage relational databases.',
 'Learn SQL fundamentals', @priya);

-- 3. APPROVAL STATUS (one approved, one pending, one draft)
INSERT INTO approval_status
(lesson_id, teacher_id, status, feedback, approved_at)
VALUES
((SELECT lesson_id FROM lessons WHERE lesson_title = 'Introduction to Python'),
 @arun, 'APPROVED', 'Lesson approved', NOW()),

((SELECT lesson_id FROM lessons WHERE lesson_title = 'Variables in Python'),
 @arun, 'PENDING', 'Waiting for teacher review', NULL),

((SELECT lesson_id FROM lessons WHERE lesson_title = 'Introduction to SQL'),
 @priya, 'DRAFT', 'Generated, not yet submitted', NULL);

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
