-- Check if the cleaning metadata columns exist in file_catalog table
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'file_catalog' 
AND column_name IN (
    'cleaning_started_at',
    'cleaning_completed_at', 
    'cleaning_duration_seconds',
    'cleaning_records_processed',
    'cleaning_records_modified',
    'cleaning_error_message'
)
ORDER BY column_name;
