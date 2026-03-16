-- ============================================================================
-- DataForge AI - DASM Module
-- Seed Data: Default Demo Project
-- ============================================================================
-- IDEMPOTENT VERSION: Safe to run multiple times
-- Creates a sample project with waves for testing/demo purposes
-- CORRECTED: Uses actual column names matching current schema
-- ============================================================================

\echo '🌱 Creating default demo project...'

-- ========================================
-- 1. DEFAULT PROJECT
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
    'active',
    NOW(),
    NOW()
)
ON CONFLICT (project_code) DO NOTHING;

\echo '  ✅ Default project created'

-- ========================================
-- 2. DEFAULT WAVES (CRP1, DEV1, SIT, UAT, PROD)
-- ========================================

INSERT INTO waves (
    id,
    project_id,
    wave_code,
    wave_name,
    wave_number,
    description,
    planned_start_date,
    planned_end_date,
    status,
    created_at,
    updated_at
) VALUES
(
    'a0000001-0000-0000-0000-000000000001'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'CRP1',
    'Conference Room Pilot 1',
    1,
    'First conference room pilot wave',
    '2025-01-15'::date,
    '2025-02-28'::date,
    'active',
    NOW(),
    NOW()
),
(
    'a0000002-0000-0000-0000-000000000002'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'DEV1',
    'Development Environment 1',
    2,
    'Development environment wave',
    '2025-03-01'::date,
    '2025-04-30'::date,
    'active',
    NOW(),
    NOW()
),
(
    'a0000003-0000-0000-0000-000000000003'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'SIT',
    'System Integration Testing',
    3,
    'System integration testing wave',
    '2025-05-01'::date,
    '2025-06-30'::date,
    'draft',
    NOW(),
    NOW()
),
(
    'a0000004-0000-0000-0000-000000000004'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'UAT',
    'User Acceptance Testing',
    4,
    'User acceptance testing wave',
    '2025-07-01'::date,
    '2025-09-30'::date,
    'draft',
    NOW(),
    NOW()
),
(
    'a0000005-0000-0000-0000-000000000005'::uuid,
    'd0000000-0000-0000-0000-000000000001'::uuid,
    'PROD',
    'Production Go-Live',
    5,
    'Production go-live wave',
    '2025-10-01'::date,
    '2025-12-31'::date,
    'draft',
    NOW(),
    NOW()
)
ON CONFLICT (project_id, wave_code) DO NOTHING;

\echo '  ✅ Default waves created: CRP1, DEV1, SIT, UAT, PROD'

-- ========================================
-- 3. VERIFICATION
-- ========================================

DO $$
DECLARE
    wave_count INTEGER;
BEGIN
    SELECT COUNT(*) INTO wave_count
    FROM waves
    WHERE project_id = 'd0000000-0000-0000-0000-000000000001'::uuid;

    RAISE NOTICE '  ✅ Demo project verified with % waves', wave_count;
END $$;

\echo '✅ Default demo project seed complete!'
\echo ''
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  DEFAULT DEMO PROJECT CREATED'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  📁 Project: DEMO_PROJ'
\echo '  🏢 Target: Oracle Fusion Cloud'
\echo '  🌊 Waves: CRP1, DEV1, SIT, UAT, PROD'
\echo '  📅 Go-Live: Dec 2025'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo ''
