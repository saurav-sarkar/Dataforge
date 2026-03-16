-- ============================================================================
-- DataForge AI - Platform Database Initialization
-- PostgreSQL Extensions and Settings
-- ============================================================================
-- This script runs ONLY on first database creation
-- Location: deploy/init-db.sql
-- ============================================================================

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable cryptographic functions (for password hashing if needed)
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Enable case-insensitive text type (useful for email/username)
CREATE EXTENSION IF NOT EXISTS citext;

-- Enable full-text search enhancements
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Enable B-tree GIN indexing (performance for JSONB)
CREATE EXTENSION IF NOT EXISTS btree_gin;

-- Optional: PostGIS for geospatial data (address enrichment, future use)
-- Uncomment if needed:
-- CREATE EXTENSION IF NOT EXISTS postgis;

-- Set timezone to UTC
ALTER DATABASE dataforge_platform SET timezone TO 'UTC';

-- Logging
DO $$
BEGIN
    RAISE NOTICE '✅ PostgreSQL extensions initialized successfully';
    RAISE NOTICE '   - uuid-ossp: UUID generation';
    RAISE NOTICE '   - pgcrypto: Cryptographic functions';
    RAISE NOTICE '   - citext: Case-insensitive text';
    RAISE NOTICE '   - pg_trgm: Trigram matching';
    RAISE NOTICE '   - btree_gin: GIN indexing';
END $$;
