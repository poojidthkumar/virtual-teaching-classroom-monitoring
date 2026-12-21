-- ==========================================
-- LearnX - M1-K02
-- CREATE DATABASE (run this file first)
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- Safe to run many times: it never deletes an existing database.
-- (The old version used DROP DATABASE, which erased all data on every run.)
-- To start from a completely empty database on purpose, use
-- M1-K02_00_reset_database_DESTRUCTIVE.sql instead.

CREATE DATABASE IF NOT EXISTS virtual_ai_teacher
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE virtual_ai_teacher;
