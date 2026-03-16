-- ============================================================================
-- DataForge AI - DASM Module  
-- Seed Data: Deployment Environments (Standard Environments)
-- ============================================================================
-- IDEMPOTENT VERSION: Safe to run multiple times
-- Location: migrations/seed_data/03-seed-deployment-environments.sql
-- ============================================================================
-- NOTE: This requires a project_id. Run this AFTER creating your first project
-- or modify to use a specific project_id.
-- ============================================================================

\echo '🌱 Loading Deployment Environments seed data...'

-- ========================================
-- DEPLOYMENT ENVIRONMENTS TEMPLATE
-- ========================================
-- Copy this block and replace :project_id with your actual project UUID
-- Example: '550e8400-e29b-41d4-a716-446655440000'::uuid

-- To insert for a specific project, run:
/*
INSERT INTO deployment_environments (
    id, project_id, environment_code, environment_name, environment_type,
    description, sequence_order, is_production, requires_approval, is_active,
    created_by, created_at, updated_at
) VALUES 

-- Development Environment 1
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'DEV1',
    'Development 1',
    'development',
    'Primary development environment for initial testing and development work',
    10,
    false,
    false,
    true,
    'system',
    NOW(),
    NOW()
),

-- Development Environment 2
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'DEV2',
    'Development 2',
    'development',
    'Secondary development environment for parallel development streams',
    20,
    false,
    false,
    true,
    'system',
    NOW(),
    NOW()
),

-- System Integration Testing
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'SIT',
    'System Integration Testing',
    'testing',
    'SIT environment for integration testing between modules',
    30,
    false,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- User Acceptance Testing
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'UAT',
    'User Acceptance Testing',
    'testing',
    'UAT environment for business user validation and acceptance',
    40,
    false,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- Performance Testing
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'PERF',
    'Performance Testing',
    'testing',
    'Performance and volume testing environment',
    50,
    false,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- Pre-Production / Staging
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'PREPROD',
    'Pre-Production',
    'staging',
    'Pre-production staging environment - production mirror for final validation',
    60,
    false,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- Production
(
    gen_random_uuid(),
    'YOUR_PROJECT_ID_HERE'::uuid,
    'PROD',
    'Production',
    'production',
    'Production environment - live system',
    100,
    true,
    true,
    true,
    'system',
    NOW(),
    NOW()
)

ON CONFLICT (project_id, environment_code) DO NOTHING;
*/

\echo '  ℹ️  Deployment Environments template ready'
\echo '  ℹ️  Replace YOUR_PROJECT_ID_HERE with actual project UUID and uncomment'
\echo '✅ Deployment Environments seed data template loaded!'


-- ============================================================================
-- FUNCTION: Create standard environments for a project
-- ============================================================================
-- Creates all standard environments for a given project
-- Usage: SELECT create_standard_environments('your-project-uuid'::uuid);

CREATE OR REPLACE FUNCTION create_standard_environments(p_project_id UUID)
RETURNS TABLE (
    environment_code VARCHAR,
    environment_name VARCHAR,
    created BOOLEAN
) AS $$
BEGIN
    -- DEV1
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'DEV1', 'Development 1', 'development', 'Primary development environment', 10, false, false, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- DEV2
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'DEV2', 'Development 2', 'development', 'Secondary development environment', 20, false, false, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- SIT
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'SIT', 'System Integration Testing', 'testing', 'SIT environment for integration testing', 30, false, true, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- UAT
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'UAT', 'User Acceptance Testing', 'testing', 'UAT environment for business validation', 40, false, true, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- PERF
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'PERF', 'Performance Testing', 'testing', 'Performance and volume testing', 50, false, true, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- PREPROD
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'PREPROD', 'Pre-Production', 'staging', 'Pre-production staging environment', 60, false, true, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- PROD
    INSERT INTO deployment_environments (project_id, environment_code, environment_name, environment_type, description, sequence_order, is_production, requires_approval, created_by)
    VALUES (p_project_id, 'PROD', 'Production', 'production', 'Production environment', 100, true, true, 'system')
    ON CONFLICT (project_id, environment_code) DO NOTHING;
    
    -- Return results
    RETURN QUERY
    SELECT 
        de.environment_code::VARCHAR,
        de.environment_name::VARCHAR,
        true as created
    FROM deployment_environments de
    WHERE de.project_id = p_project_id
    ORDER BY de.sequence_order;
END;
$$ LANGUAGE plpgsql;

\echo '✅ Function create_standard_environments() created!'
\echo '  Usage: SELECT * FROM create_standard_environments(''your-project-uuid''::uuid);'
