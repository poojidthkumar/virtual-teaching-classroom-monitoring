-- ==========================================
-- LearnX - M1-K05
-- INDEXES FOR FREQUENT FILTERS
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- Fix: the K05 files only checked indexes. MySQL already indexes primary
-- keys, UNIQUE columns and foreign keys; these add the two filters used
-- in the EXPLAIN tests that had no index.

USE virtual_ai_teacher;

CREATE INDEX idx_users_role ON users (role);
CREATE INDEX idx_approval_status_status ON approval_status (status);

SHOW INDEX FROM users;
SHOW INDEX FROM approval_status;
