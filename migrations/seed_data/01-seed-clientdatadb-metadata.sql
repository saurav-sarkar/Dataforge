-- ============================================================================
-- DataForge AI - Client Data Database
-- Metadata Tables for Version Tracking
-- ============================================================================
-- Creates metadata tables to track dynamic client data tables
-- Each entity/endpoint will have versioned tables per wave
-- Location: migrations/seed_data/05-seed-clientdata-metadata.sql
-- ============================================================================
-- Execute on: dataforge_clientdata database
-- ============================================================================

\echo '🌱 Creating Client Data DB metadata tables...'

-- ========================================
-- 1. DATA VERSION REGISTRY
-- ========================================
-- Tracks all data versions across waves and stages

CREATE TABLE IF NOT EXISTS data_version_registry (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL,
    wave_code VARCHAR(50) NOT NULL,
    entity_code VARCHAR(100) NOT NULL,
    endpoint_name VARCHAR(200),
    version_stage VARCHAR(50) NOT NULL, -- INITIAL, TRANSFORMED, ENRICHED, VALIDATED, FINAL_LOAD
    version_number INTEGER NOT NULL DEFAULT 1,
    table_name VARCHAR(200) NOT NULL, -- Physical table name
    record_count BIGINT DEFAULT 0,
    file_source VARCHAR(500),
    loaded_at TIMESTAMPTZ DEFAULT NOW(),
    loaded_by VARCHAR(100),
    is_current BOOLEAN DEFAULT true,
    metadata JSONB, -- Flexible metadata storage
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(project_id, wave_code, entity_code, version_stage, version_number)
);

CREATE INDEX idx_dvr_project_wave ON data_version_registry(project_id, wave_code);
CREATE INDEX idx_dvr_entity ON data_version_registry(entity_code);
CREATE INDEX idx_dvr_table ON data_version_registry(table_name);
CREATE INDEX idx_dvr_stage ON data_version_registry(version_stage);
CREATE INDEX idx_dvr_current ON data_version_registry(is_current) WHERE is_current = true;

\echo '  ✅ data_version_registry table created'

-- ========================================
-- 2. WAVE DATA ENVIRONMENTS
-- ========================================
-- Pre-seed standard wave environments

CREATE TABLE IF NOT EXISTS wave_environments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    wave_code VARCHAR(50) UNIQUE NOT NULL,
    wave_name VARCHAR(200) NOT NULL,
    environment_type VARCHAR(50) NOT NULL, -- CRP, DEV, SIT, UAT, PREPROD, PROD
    sequence_order INTEGER NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Seed standard wave environments
INSERT INTO wave_environments (wave_code, wave_name, environment_type, sequence_order, description) VALUES
('CRP1', 'Conference Room Pilot 1', 'CRP', 1, 'Initial proof of concept and process validation'),
('CRP2', 'Conference Room Pilot 2', 'CRP', 2, 'Second iteration with refined processes'),
('DEV1', 'Development Environment 1', 'DEV', 3, 'Primary development and testing'),
('DEV2', 'Development Environment 2', 'DEV', 4, 'Secondary development environment'),
('SIT', 'System Integration Testing', 'SIT', 5, 'Integration testing with all modules'),
('UAT', 'User Acceptance Testing', 'UAT', 6, 'Business user validation'),
('PREPROD', 'Pre-Production', 'PREPROD', 7, 'Final validation before production'),
('PROD', 'Production', 'PROD', 8, 'Live production environment')
ON CONFLICT (wave_code) DO NOTHING;

\echo '  ✅ wave_environments table created and seeded'

-- ========================================
-- 3. DYNAMIC TABLE REGISTRY
-- ========================================
-- Tracks dynamically created tables per endpoint schema

CREATE TABLE IF NOT EXISTS dynamic_table_registry (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(200) UNIQUE NOT NULL,
    entity_code VARCHAR(100) NOT NULL,
    endpoint_name VARCHAR(200),
    wave_code VARCHAR(50),
    version_stage VARCHAR(50),
    schema_definition JSONB, -- Stores column definitions
    table_ddl TEXT, -- Full CREATE TABLE statement
    created_from_template BOOLEAN DEFAULT false,
    template_name VARCHAR(200),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_dtr_entity ON dynamic_table_registry(entity_code);
CREATE INDEX idx_dtr_endpoint ON dynamic_table_registry(endpoint_name);
CREATE INDEX idx_dtr_wave ON dynamic_table_registry(wave_code);
CREATE INDEX idx_dtr_stage ON dynamic_table_registry(version_stage);

\echo '  ✅ dynamic_table_registry table created'

-- ========================================
-- 4. TRANSFORMATION AUDIT TRAIL
-- ========================================
-- Tracks all transformations between versions

CREATE TABLE IF NOT EXISTS transformation_audit (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_version_id UUID REFERENCES data_version_registry(id),
    target_version_id UUID REFERENCES data_version_registry(id),
    transformation_type VARCHAR(100), -- CLEANSING, ENRICHMENT, VALIDATION, STANDARDIZATION
    transformation_name VARCHAR(200),
    rule_id UUID, -- Links to platform_db.rules
    records_processed BIGINT,
    records_modified BIGINT,
    records_rejected BIGINT,
    execution_duration_seconds NUMERIC(10,2),
    executed_at TIMESTAMPTZ DEFAULT NOW(),
    executed_by VARCHAR(100),
    execution_status VARCHAR(50), -- SUCCESS, FAILED, PARTIAL
    error_message TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ta_source ON transformation_audit(source_version_id);
CREATE INDEX idx_ta_target ON transformation_audit(target_version_id);
CREATE INDEX idx_ta_type ON transformation_audit(transformation_type);
CREATE INDEX idx_ta_executed ON transformation_audit(executed_at);

\echo '  ✅ transformation_audit table created'

-- ========================================
-- 5. LOAD STAGING REGISTRY
-- ========================================
-- Tracks data prepared for ERP load per wave

CREATE TABLE IF NOT EXISTS load_staging_registry (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL,
    wave_code VARCHAR(50) NOT NULL,
    entity_code VARCHAR(100) NOT NULL,
    endpoint_name VARCHAR(200) NOT NULL,
    staging_table_name VARCHAR(200) NOT NULL,
    source_version_id UUID REFERENCES data_version_registry(id),
    record_count BIGINT DEFAULT 0,
    validation_status VARCHAR(50), -- PENDING, VALIDATED, REJECTED
    load_ready BOOLEAN DEFAULT false,
    load_batch_id UUID,
    prepared_at TIMESTAMPTZ DEFAULT NOW(),
    prepared_by VARCHAR(100),
    loaded_at TIMESTAMPTZ,
    load_status VARCHAR(50), -- PENDING, IN_PROGRESS, SUCCESS, FAILED
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(project_id, wave_code, entity_code, endpoint_name)
);

CREATE INDEX idx_lsr_project_wave ON load_staging_registry(project_id, wave_code);
CREATE INDEX idx_lsr_entity ON load_staging_registry(entity_code);
CREATE INDEX idx_lsr_endpoint ON load_staging_registry(endpoint_name);
CREATE INDEX idx_lsr_status ON load_staging_registry(load_status);
CREATE INDEX idx_lsr_ready ON load_staging_registry(load_ready) WHERE load_ready = true;

\echo '  ✅ load_staging_registry table created'

-- ========================================
-- 6. DATA LINEAGE TRACKING
-- ========================================
-- Tracks field-level lineage across transformations

CREATE TABLE IF NOT EXISTS data_lineage (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    entity_code VARCHAR(100) NOT NULL,
    source_table VARCHAR(200) NOT NULL,
    source_column VARCHAR(200) NOT NULL,
    target_table VARCHAR(200) NOT NULL,
    target_column VARCHAR(200) NOT NULL,
    transformation_logic TEXT,
    transformation_type VARCHAR(100),
    confidence_score NUMERIC(3,2), -- 0.00 to 1.00
    is_derived BOOLEAN DEFAULT false,
    derivation_formula TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by VARCHAR(100)
);

CREATE INDEX idx_dl_entity ON data_lineage(entity_code);
CREATE INDEX idx_dl_source ON data_lineage(source_table, source_column);
CREATE INDEX idx_dl_target ON data_lineage(target_table, target_column);

\echo '  ✅ data_lineage table created'

-- ========================================
-- 7. VERIFICATION
-- ========================================

DO $$
DECLARE
    table_count INTEGER;
    wave_count INTEGER;
BEGIN
    -- Count metadata tables created
    SELECT COUNT(*) INTO table_count
    FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name IN (
        'data_version_registry',
        'wave_environments', 
        'dynamic_table_registry',
        'transformation_audit',
        'load_staging_registry',
        'data_lineage'
      );
    
    -- Count wave environments
    SELECT COUNT(*) INTO wave_count
    FROM wave_environments;
    
    RAISE NOTICE '  ✅ Metadata tables created: %', table_count;
    RAISE NOTICE '  ✅ Wave environments seeded: %', wave_count;
END $$;

\echo '✅ Client Data DB metadata initialization complete!'
\echo ''
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  CLIENT DATA DATABASE - METADATA TABLES'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  📊 data_version_registry - Version tracking'
\echo '  🌊 wave_environments - 8 standard waves seeded'
\echo '  📋 dynamic_table_registry - Dynamic table tracking'
\echo '  🔄 transformation_audit - Transformation history'
\echo '  📦 load_staging_registry - Load preparation'
\echo '  🔗 data_lineage - Field-level lineage'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo '  Note: Dynamic entity tables will be created'
\echo '        automatically based on endpoint schemas'
\echo '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'
\echo ''
