
-- ==========================================
-- LearnX - M1-K03
-- TASK: LESSONS, TOPICS & APPROVAL_STATUS
-- ==========================================

USE virtual_ai_teacher;

-- ==========================================
-- 1. CREATE TOPICS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS topics (
    topic_id INT AUTO_INCREMENT PRIMARY KEY,

    course_id INT NOT NULL,

    unit_name VARCHAR(150) NOT NULL,

    topic_name VARCHAR(200) NOT NULL,

    description TEXT,

    learning_objectives TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_topic_course
        FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT uq_course_topic
        UNIQUE (course_id, topic_name)
);

-- ==========================================
-- 2. CREATE LESSONS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS lessons (
    lesson_id INT AUTO_INCREMENT PRIMARY KEY,

    topic_id INT NOT NULL,

    lesson_title VARCHAR(200) NOT NULL,

    lesson_content LONGTEXT,

    learning_objectives TEXT,

    generated_by INT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_lesson_topic
        FOREIGN KEY (topic_id)
        REFERENCES topics(topic_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_lesson_creator
        FOREIGN KEY (generated_by)
        REFERENCES users(user_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
);

-- ==========================================
-- 3. CREATE APPROVAL_STATUS TABLE
-- ==========================================

CREATE TABLE IF NOT EXISTS approval_status (
    approval_id INT AUTO_INCREMENT PRIMARY KEY,

    lesson_id INT NOT NULL,

    teacher_id INT NOT NULL,

    status ENUM(
        'DRAFT',
        'PENDING',
        'APPROVED',
        'REJECTED'
    ) NOT NULL DEFAULT 'DRAFT',

    feedback TEXT,

    approved_at TIMESTAMP NULL DEFAULT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_approval_lesson
        FOREIGN KEY (lesson_id)
        REFERENCES lessons(lesson_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_approval_teacher
        FOREIGN KEY (teacher_id)
        REFERENCES users(user_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,

    CONSTRAINT uq_lesson_approval
        UNIQUE (lesson_id)
);

-- Fix: sample topics, lessons and approvals moved to
-- seed-data/M1-K04_02_seed_topics_lessons_approvals.sql

-- ==========================================
-- 7. VERIFY ALL TABLES
-- ==========================================

SHOW TABLES;

DESCRIBE topics;
DESCRIBE lessons;
DESCRIBE approval_status;

-- ==========================================
-- LearnX M1-K03 COMPLETED
-- ==========================================
