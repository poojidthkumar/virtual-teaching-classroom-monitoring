-- ==========================================
-- LearnX - M1-K02 (OPTIONAL, DESTRUCTIVE)
-- DELETES the whole virtual_ai_teacher database and creates it again.
-- ALL DATA IS LOST. Take a backup first:
--   mysqldump -u root -p --databases virtual_ai_teacher > backup_learnx.sql
-- Do NOT run this in the normal run order. Use it only when you want a clean start.
-- ==========================================

DROP DATABASE IF EXISTS virtual_ai_teacher;

CREATE DATABASE virtual_ai_teacher
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE virtual_ai_teacher;
