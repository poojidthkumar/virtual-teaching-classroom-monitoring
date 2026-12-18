USE virtual_ai_teacher;

-- Check all existing indexes

SELECT
    TABLE_NAME,
    INDEX_NAME,
    COLUMN_NAME,
    NON_UNIQUE
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = 'virtual_ai_teacher'
ORDER BY TABLE_NAME, INDEX_NAME;