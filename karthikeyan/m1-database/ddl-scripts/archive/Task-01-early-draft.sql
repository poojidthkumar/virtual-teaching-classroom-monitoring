-- ARCHIVED EARLY DRAFT (07-12-2026). DO NOT RUN.
-- Replaced by M1-K02 and M1-K03. It created users/lessons with different
-- columns, which blocked CREATE TABLE IF NOT EXISTS in the later scripts.


-- TASK 01: VIRTUAL AI TEACHER SYSTEM
-- Create Database

CREATE DATABASE virtual_ai_teacher;

USE virtual_ai_teacher;

-- TABLE 1: USERS

CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- TABLE 2: COURSES

CREATE TABLE courses (
    course_id INT AUTO_INCREMENT PRIMARY KEY,
    course_name VARCHAR(100) NOT NULL,
    course_code VARCHAR(20) NOT NULL UNIQUE,
    class_name VARCHAR(50) NOT NULL,
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- TABLE 3: LESSONS

CREATE TABLE lessons (
    lesson_id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    created_by INT NOT NULL,
    lesson_title VARCHAR(150) NOT NULL,
    topic VARCHAR(150),
    content TEXT,
    approval_status VARCHAR(20) DEFAULT 'PENDING',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_lesson_course
        FOREIGN KEY (course_id)
        REFERENCES courses(course_id),

    CONSTRAINT fk_lesson_user
        FOREIGN KEY (created_by)
        REFERENCES users(user_id),

    CONSTRAINT chk_approval_status
        CHECK (approval_status IN
        ('PENDING', 'APPROVED', 'REJECTED'))
);

-- VERIFY TABLES

SHOW TABLES;

DESCRIBE users;
DESCRIBE courses;
DESCRIBE lessons;