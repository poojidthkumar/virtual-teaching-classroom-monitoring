-- ==========================================
-- LearnX - M1-K05
-- INDEXES FOR FREQUENT FILTERS
-- DEVELOPER: KARTHIKEYAN G
-- ==========================================
-- MySQL already indexes primary keys, UNIQUE columns and foreign keys; these add
-- the two filters used in the EXPLAIN tests that had no index.
--
-- Safe to run many times: MySQL has no "CREATE INDEX IF NOT EXISTS", so each index
-- is created only when information_schema says it is missing.
-- (The old version failed with ERROR 1061 Duplicate key name on the second run.)

USE virtual_ai_teacher;

-- idx_users_role
SET @idx_exists = (
    SELECT COUNT(*) FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'users'
      AND INDEX_NAME = 'idx_users_role');
SET @ddl = IF(@idx_exists = 0,
    'CREATE INDEX idx_users_role ON users (role)',
    'SELECT ''idx_users_role already exists, skipped'' AS info');
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- idx_approval_status_status
SET @idx_exists = (
    SELECT COUNT(*) FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = 'approval_status'
      AND INDEX_NAME = 'idx_approval_status_status');
SET @ddl = IF(@idx_exists = 0,
    'CREATE INDEX idx_approval_status_status ON approval_status (status)',
    'SELECT ''idx_approval_status_status already exists, skipped'' AS info');
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SHOW INDEX FROM users;
SHOW INDEX FROM approval_status;
