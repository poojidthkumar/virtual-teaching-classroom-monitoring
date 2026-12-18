-- ==========================================
-- LearnX - M1-K02
-- CREATE DATABASE (run this file first)
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- Fix: Task-01 and TASK-02/03 used the same database, so the old
-- Task-01 tables blocked the new ones. Start from a clean database.

DROP DATABASE IF EXISTS virtual_ai_teacher;

CREATE DATABASE virtual_ai_teacher
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE virtual_ai_teacher;
