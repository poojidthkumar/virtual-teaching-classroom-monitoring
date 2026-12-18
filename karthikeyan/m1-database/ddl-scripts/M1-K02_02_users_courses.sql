
-- ==========================================
-- LearnX - M1-K02
-- DATABASE: USERS & COURSES
-- ==========================================
USE virtual_ai_teacher;

-- 2. CREATE USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('ADMIN', 'TEACHER', 'STUDENT')
        NOT NULL DEFAULT 'STUDENT',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. CREATE COURSES TABLE
CREATE TABLE IF NOT EXISTS courses (
    course_id INT AUTO_INCREMENT PRIMARY KEY,
    course_name VARCHAR(150) NOT NULL,
    course_code VARCHAR(30) NOT NULL UNIQUE,
    description TEXT,
    created_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_course_creator
        FOREIGN KEY (created_by)
        REFERENCES users(user_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- Fix: sample users and courses moved to seed-data/M1-K04 to avoid
-- duplicate email and course_code errors when the seed file runs.

-- 6. VERIFY DATABASE TABLES
SHOW TABLES;

-- 7. VERIFY USERS TABLE
DESCRIBE users;

SELECT * FROM users;

-- 8. VERIFY COURSES TABLE
DESCRIBE courses;

SELECT * FROM courses;

-- ==========================================
-- LearnX M1-K02 COMPLETED
-- ==========================================
