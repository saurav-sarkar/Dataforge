-- ============================================================================
-- DataForge AI - DASM Module  
-- Seed Data: RACI Roles (15 roles + 1 Super Admin)
-- ============================================================================
-- IDEMPOTENT VERSION: Safe to run multiple times
-- Converted from Python to pure SQL for deployment automation
-- Location: migrations/seed_data/02-seed-raci-roles.sql
-- ============================================================================

\echo '🌱 Loading RACI Roles seed data...'

-- ========================================
-- RACI ROLES: 15 + 1 SUPER_ADMIN
-- ========================================

INSERT INTO roles (
    id, role_code, role_name, description, permissions,
    can_sign_off, sign_off_scope, raci_responsibilities,
    is_active, is_system_role, created_by, created_at, updated_at
) VALUES

-- ========================================
-- SUPER ADMIN ROLE (For default Admin user)
-- ========================================
(
    '00000000-0000-0000-0000-000000000000'::uuid,
    'SUPER_ADMIN',
    'Super Administrator',
    'Full system access with all permissions across all modules and features',
    '{
        "projects": ["read", "create", "update", "delete", "archive"],
        "waves": ["read", "create", "update", "delete"],
        "batches": ["read", "create", "update", "delete"],
        "datasets": ["read", "create", "update", "delete", "upload", "approve", "profile", "quality_check"],
        "oracle_configs": ["read", "create", "update", "delete"],
        "oracle_templates": ["read", "create", "update", "delete", "validate"],
        "oracle_payloads": ["read", "create", "update", "delete", "validate"],
        "oracle_loads": ["read", "create", "submit", "cancel", "retry", "monitor"],
        "reconciliations": ["read", "create", "execute", "trigger", "approve"],
        "reconciliation_discrepancies": ["read", "create", "update", "resolve"],
        "sign_offs": ["read", "create", "approve", "revoke"],
        "reports": ["read", "export", "generate", "dashboard", "financial", "performance_analytics", "quality_metrics"],
        "issues": ["read", "create", "update", "assign", "close"],
        "decisions": ["read", "create", "update", "approve"],
        "users": ["read", "create", "update", "delete"],
        "user_roles": ["read", "create", "update", "delete"],
        "system": ["admin", "configure", "audit"]
    }'::jsonb,
    true,
    'global',
    '{}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 1. PROJECT MANAGER
-- ========================================
(
    uuid_generate_v4(),
    'PM',
    'Project Manager',
    'Overall program delivery governance and integrated planning for Data Conversion',
    '{
        "projects": ["read", "create", "update", "delete"],
        "waves": ["read", "create", "update", "delete"],
        "batches": ["read", "create", "update"],
        "datasets": ["read"],
        "sign_offs": ["read", "create", "approve"],
        "reports": ["read", "export", "generate"],
        "issues": ["read", "create", "update"],
        "decisions": ["read", "create"],
        "users": ["read"],
        "user_roles": ["read"]
    }'::jsonb,
    true,
    'project_governance',
    '{"DCV-01": "A", "DCV-11": "A", "DCV-12": "A", "DCV-16": "A", "DCV-17": "I", "DCV-18": "I"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 2. DATA CONVERSION LEAD
-- ========================================
(
    uuid_generate_v4(),
    'DC_LEAD',
    'Data Conversion Lead',
    'End-to-end accountable owner of conversion strategy, cycles and data readiness',
    '{
        "projects": ["read", "update"],
        "waves": ["read", "create", "update"],
        "batches": ["read", "create", "update"],
        "datasets": ["read", "create", "update", "upload"],
        "oracle_configs": ["read", "create", "update"],
        "oracle_templates": ["read", "create", "update"],
        "oracle_payloads": ["read", "create", "validate"],
        "oracle_loads": ["read", "create", "submit", "cancel", "retry"],
        "reconciliations": ["read", "trigger", "approve"],
        "sign_offs": ["read", "create", "approve"],
        "reports": ["read", "export", "generate"],
        "issues": ["read", "create", "update", "assign"],
        "decisions": ["read", "create", "update"]
    }'::jsonb,
    true,
    'dcv_cycles',
    '{"DCV-01": "R", "DCV-02": "A", "DCV-03": "A", "DCV-04": "A", "DCV-05": "A", "DCV-06": "A", "DCV-12": "R", "DCV-13": "A", "DCV-17": "A"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 3. FUNCTIONAL DATA OWNER
-- ========================================
(
    uuid_generate_v4(),
    'FUNC_OWNER',
    'Functional Data Owner',
    'Business owners for each domain (GL/AP/AR/FA/CM/Projects)',
    '{
        "projects": ["read"],
        "waves": ["read"],
        "datasets": ["read", "approve"],
        "oracle_loads": ["read"],
        "reconciliations": ["read", "approve"],
        "reconciliation_discrepancies": ["read", "resolve"],
        "sign_offs": ["read", "approve"],
        "reports": ["read", "export"],
        "issues": ["read", "create"],
        "decisions": ["read", "approve"]
    }'::jsonb,
    true,
    'domain',
    '{"DCV-01": "C", "DCV-02": "S", "DCV-03": "R", "DCV-04": "S", "DCV-14": "S", "DCV-15": "C", "DCV-21": "S"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 4. DATA GOVERNANCE LEAD
-- ========================================
(
    uuid_generate_v4(),
    'DATA_GOV',
    'Data Governance Lead',
    'Owner of data quality standards, profiling and cleansing governance',
    '{
        "projects": ["read"],
        "datasets": ["read", "profile", "quality_check"],
        "oracle_loads": ["read"],
        "reconciliations": ["read"],
        "issues": ["read", "create", "update", "assign"],
        "decisions": ["read", "create"],
        "reports": ["read", "quality_metrics"]
    }'::jsonb,
    false,
    null,
    '{"DCV-02": "R", "DCV-03": "C", "DCV-04": "C", "DCV-07": "C", "DCV-08": "C", "DCV-14": "C"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 5. TECHNICAL MIGRATION LEAD
-- ========================================
(
    uuid_generate_v4(),
    'TECH_LEAD',
    'Technical Migration Lead',
    'Technical architecture and execution owner for ETL/load runs',
    '{
        "projects": ["read"],
        "waves": ["read"],
        "datasets": ["read", "create"],
        "oracle_configs": ["read", "create", "update"],
        "oracle_templates": ["read", "create", "update", "validate"],
        "oracle_payloads": ["read", "create", "validate"],
        "oracle_loads": ["read", "create", "submit", "cancel", "retry"],
        "reconciliations": ["read", "trigger"],
        "sign_offs": ["read", "approve"],
        "reports": ["read", "performance_analytics"],
        "issues": ["read", "create", "update"]
    }'::jsonb,
    true,
    'technical',
    '{"DCV-05": "R", "DCV-06": "R", "DCV-07": "A", "DCV-08": "A", "DCV-09": "A", "DCV-10": "A", "DCV-13": "R", "DCV-17": "C", "DCV-18": "A"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 6. DATA ENGINEER
-- ========================================
(
    uuid_generate_v4(),
    'DATA_ENG',
    'Data Engineer',
    'Build and operate ETL pipeline and validations',
    '{
        "datasets": ["read", "create", "update", "upload"],
        "oracle_payloads": ["read", "create", "validate"],
        "oracle_loads": ["read", "submit"],
        "reports": ["read"],
        "issues": ["read", "create"]
    }'::jsonb,
    false,
    null,
    '{"DCV-04": "C", "DCV-07": "R", "DCV-08": "R", "DCV-10": "C", "DCV-13": "R"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 7. CONVERSION DEVELOPER
-- ========================================
(
    uuid_generate_v4(),
    'CONV_DEV',
    'Conversion Developer',
    'Fusion loader specialist (FBDI/ADFdi/REST etc.)',
    '{
        "oracle_configs": ["read"],
        "oracle_templates": ["read", "create", "update", "validate"],
        "oracle_payloads": ["read", "create"],
        "oracle_loads": ["read", "submit"],
        "issues": ["read", "create", "update"]
    }'::jsonb,
    false,
    null,
    '{"DCV-04": "C", "DCV-05": "C", "DCV-09": "R", "DCV-11": "C", "DCV-13": "R"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 8. INTEGRATION/MIDDLEWARE SPECIALIST
-- ========================================
(
    uuid_generate_v4(),
    'INTEGRATION',
    'Integration/Middleware Specialist',
    'Orchestrates file movement and interface scheduling/monitoring',
    '{
        "oracle_configs": ["read", "update"],
        "oracle_loads": ["read", "monitor"],
        "reports": ["read"]
    }'::jsonb,
    false,
    null,
    '{"DCV-06": "C", "DCV-10": "R", "DCV-11": "C", "DCV-13": "C"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 9. ENVIRONMENT ADMIN
-- ========================================
(
    uuid_generate_v4(),
    'ENV_ADMIN',
    'Environment Admin',
    'Manages environments, access, refreshes, and operational readiness',
    '{
        "users": ["read", "create", "update"],
        "user_roles": ["read", "create", "update"]
    }'::jsonb,
    true,
    'environment',
    '{"DCV-06": "C", "DCV-09": "C", "DCV-10": "C", "DCV-11": "S", "DCV-13": "C"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 10. DATA VALIDATION ANALYST
-- ========================================
(
    uuid_generate_v4(),
    'DATA_VAL',
    'Data Validation Analyst',
    'Execute reconciliations and evidence creation',
    '{
        "datasets": ["read"],
        "oracle_loads": ["read"],
        "reconciliations": ["read", "execute"],
        "reconciliation_discrepancies": ["read", "create", "update", "resolve"],
        "reports": ["read", "export"],
        "issues": ["read", "create"]
    }'::jsonb,
    false,
    null,
    '{"DCV-08": "C", "DCV-14": "R", "DCV-15": "R"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 11. TEST LEAD/DEFECT MANAGER
-- ========================================
(
    uuid_generate_v4(),
    'TEST_LEAD',
    'Test Lead/Defect Manager',
    'Owns SIT/UAT readiness and defect governance',
    '{
        "projects": ["read"],
        "datasets": ["read"],
        "oracle_loads": ["read"],
        "issues": ["read", "create", "update", "assign", "close"],
        "decisions": ["read", "create"],
        "sign_offs": ["read", "approve"],
        "reports": ["read", "export"]
    }'::jsonb,
    true,
    'test_readiness',
    '{"DCV-02": "I", "DCV-12": "C", "DCV-16": "S", "DCV-17": "R"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 12. PERFORMANCE/VOLUME SPECIALIST
-- ========================================
(
    uuid_generate_v4(),
    'PERF_SPEC',
    'Performance/Volume Specialist',
    'Ensures conversion completes within cutover windows',
    '{
        "oracle_loads": ["read", "monitor"],
        "reports": ["read", "performance_analytics", "export"],
        "sign_offs": ["read", "approve"]
    }'::jsonb,
    true,
    'volume_acceptance',
    '{"DCV-18": "S"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 13. CUTOVER MANAGER
-- ========================================
(
    uuid_generate_v4(),
    'CUTOVER_MGR',
    'Cutover Manager',
    'Owns end-to-end cutover runbook and command center execution',
    '{
        "projects": ["read"],
        "waves": ["read"],
        "oracle_loads": ["read", "monitor"],
        "reconciliations": ["read"],
        "sign_offs": ["read", "approve"],
        "reports": ["read", "export", "dashboard"]
    }'::jsonb,
    true,
    'cutover',
    '{"DCV-05": "C", "DCV-11": "C", "DCV-12": "C", "DCV-18": "C", "DCV-19": "S", "DCV-21": "A"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 14. FINANCE SIGN-OFF OWNER
-- ========================================
(
    uuid_generate_v4(),
    'FIN_OWNER',
    'Finance Sign-off Owner',
    'Approvers for financial correctness and business acceptance',
    '{
        "projects": ["read"],
        "datasets": ["read"],
        "oracle_loads": ["read"],
        "reconciliations": ["read", "approve"],
        "reconciliation_discrepancies": ["read"],
        "sign_offs": ["read", "approve"],
        "reports": ["read", "export", "financial"]
    }'::jsonb,
    true,
    'financial',
    '{"DCV-01": "S", "DCV-03": "S", "DCV-14": "C", "DCV-15": "S", "DCV-21": "S"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
),

-- ========================================
-- 15. HYPERCARE SUPPORT LEAD
-- ========================================
(
    uuid_generate_v4(),
    'HYPERCARE',
    'Hypercare Support Lead',
    'Owns post go-live stabilization and data issue resolution',
    '{
        "projects": ["read"],
        "datasets": ["read"],
        "oracle_loads": ["read"],
        "reconciliations": ["read"],
        "issues": ["read", "create", "update", "assign", "close"],
        "sign_offs": ["read", "approve"],
        "reports": ["read", "export"]
    }'::jsonb,
    true,
    'hypercare_exit',
    '{"DCV-23": "R", "DCV-24": "A"}'::jsonb,
    true,
    true,
    'system',
    NOW(),
    NOW()
)

ON CONFLICT (role_code) DO NOTHING;

\echo '  ✅ RACI Roles: 16 roles (1 SUPER_ADMIN + 15 RACI)'
\echo '✅ RACI Roles seed data loaded successfully!'
