-- ============================================================================
-- DataForge AI - DASM Module
-- Seed Data: Default Demo Project (CORRECTED for actual schema)
-- ============================================================================
-- CORRECTED VERSION: Matches actual projects table schema
-- Run this instead of the original seed file
-- ============================================================================

\echo '🌱 Creating default demo project (CORRECTED)...'

-- ========================================
-- 1. DEFAULT PROJECT (with actual column names)
-- ========================================

INSERT INTO projects (
    id,
    project_code,
    project_name,
    client_name,
    description,
    target_system,
    go_live_date,
    status,
    created_at,
    updated_at
) VALUES (
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'DEMO_PROJ',
    'Demo Oracle Fusion Migration',
    'Demo Client',
    'Sample project for testing DataForge AI capabilities',
    'Oracle Fusion Cloud',
    '2025-12-31'::date,
    'PLANNING',
    NOW(),
    NOW()
)
ON CONFLICT (project_code) DO NOTHING;

\echo '  ✅ Default project created'

-- ========================================
-- 2. DEFAULT WAVES
-- ========================================
-- Note: Using simpler wave structure without wave_code constraint

INSERT INTO waves (
    id,
    project_id,
    name,
    wave_number,
    status,
    created_at,
    updated_at
) VALUES 
(
    'w0000000-0000-0000-0000-000000000001'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'CRP1 - Conference Room Pilot 1',
    1,
    'ACTIVE',
    NOW(),
    NOW()
),
(
    'w0000000-0000-0000-0000-000000000002'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'DEV1 - Development Environment 1',
    2,
    'ACTIVE',
    NOW(),
    NOW()
),
(
    'w0000000-0000-0000-0000-000000000003'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'SIT - System Integration Testing',
    3,
    'ACTIVE',
    NOW(),
    NOW()
),
(
    'w0000000-0000-0000-0000-000000000004'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'UAT - User Acceptance Testing',
    4,
    'ACTIVE',
    NOW(),
    NOW()
),
(
    'w0000000-0000-0000-0000-000000000005'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'PROD - Production Go-Live',
    5,
    'ACTIVE',
    NOW(),
    NOW()
)
ON CONFLICT (id) DO NOTHING;

\echo '  ✅ Default waves created: CRP1, DEV1, SIT, UAT, PROD'

-- ========================================
-- 3. VERIFICATION
-- ========================================

DO $$
DECLARE
    wave_count INTEGER;
    project_exists BOOLEAN;
BEGIN
    -- Check if project exists
    SELECT EXISTS(
        SELECT 1 FROM projects 
        WHERE id = 'd0000000-0000-0000-0000-000000000001'::uuid
    ) INTO project_exists;
    
    IF project_exists THEN
        -- Count waves
        SELECT COUNT(*) INTO wave_count
        FROM waves
        WHERE project_id = 'd0000000-0000-0000-0000-000000000001'::uuid;
        
        RAISE NOTICE '  ✅ Demo project verified with % waves', wave_count;
    ELSE
        RAISE NOTICE '  ⚠️  Demo project creation may have failed';
    END IF;
END $$;

-- Display what was created
SELECT 
    '✅ PROJECT' as type,
    id::text,
    project_code as code,
    project_name as name,
    status::text
FROM projects 
WHERE id = 'd0000000-0000-0000-0000-000000000001'::uuid

UNION ALL

SELECT 
    '✅ WAVE' as type,
    id::text,
    wave_number::text as code,
    name,
    status::text
FROM waves
WHERE project_id = 'd0000000-0000-0000-0000-000000000001'::uuid
ORDER BY type DESC, code;

\echo ''
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  ✅ DEFAULT DEMO PROJECT CREATED'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  📁 Project: DEMO_PROJ'
\echo '  🏢 Target: Oracle Fusion Cloud'
\echo '  🌊 Waves: CRP1, DEV1, SIT, UAT, PROD'
\echo '  📅 Go-Live: Dec 2025'
\echo '  🆔 Project ID: d0000000-0000-0000-0000-000000000001'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo ''
