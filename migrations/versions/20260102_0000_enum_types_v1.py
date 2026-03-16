"""DataForge AI - ENUM Type Definitions

Revision ID: 20260102_0000_enum_types_v1
Revises: None
Create Date: 2026-01-02 00:00:00

All ENUM types used across the platform - COMPLETE VERSION

CRITICAL FIX: Increases alembic_version.version_num to VARCHAR(255) to accommodate
long migration names (36+ characters). This runs FIRST before any migrations write
to alembic_version, preventing StringDataRightTruncation errors.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260102_0000_enum_types_v1'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create all ENUM types and fix alembic_version table"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Creating ENUM Types")
    print("=" * 80)
    
    # ============================================================================
    # CRITICAL FIX: Increase alembic_version.version_num column size
    # ============================================================================
    # Migration names are 36 characters.
    # This fix must run FIRST before any version_num is written.
    # ============================================================================
    print("🔧 Fixing alembic_version table...")
    op.execute("""
        ALTER TABLE alembic_version 
        ALTER COLUMN version_num TYPE VARCHAR(255);
    """)
    print("✅ alembic_version.version_num increased to VARCHAR(255)")
    print("-" * 80)
    
    # ============================================================================
    # Create all ENUM types
    # ============================================================================
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE batchstatus AS ENUM ('draft', 'uploaded', 'processing', 'completed', 'failed');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE commenttype AS ENUM ('clarification', 'justification', 'review', 'approval', 'rejection');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE datatype AS ENUM ('string', 'number', 'date', 'boolean');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE decisionimpact AS ENUM ('low', 'medium', 'high', 'critical');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE decisionstatus AS ENUM ('pending', 'approved', 'rejected', 'implemented');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE decisiontype AS ENUM ('mapping', 'transformation', 'defaulting', 'exception', 'other');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE filestatus AS ENUM ('uploaded', 'validated', 'processing', 'completed', 'failed');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE filetype AS ENUM ('csv', 'excel', 'json', 'xml');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE issueseverity AS ENUM ('low', 'medium', 'high', 'critical');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE issuesource AS ENUM ('validation', 'profiling', 'transformation', 'load', 'manual');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE issuestatus AS ENUM ('open', 'in_progress', 'resolved', 'closed', 'deferred');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE issuetype AS ENUM ('data_quality', 'mapping', 'transformation', 'technical', 'business');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE projectstatus AS ENUM ('draft', 'active', 'on_hold', 'completed', 'cancelled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE readinesscheckstatus AS ENUM ('pending', 'in_progress', 'passed', 'failed', 'skipped');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE scopetype AS ENUM ('field', 'record', 'dataset', 'batch', 'global');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE transformoperationtype AS ENUM ('map', 'filter', 'aggregate', 'join', 'pivot', 'custom');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE transformstatus AS ENUM ('draft', 'active', 'inactive', 'deprecated');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE versionstatus AS ENUM ('draft', 'validated', 'approved', 'loaded', 'archived');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    # *** CRITICAL: wavestatus was MISSING - added here! ***
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE wavestatus AS ENUM ('draft', 'active', 'on_hold', 'completed', 'cancelled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)
    
    print("✅ All ENUM types created successfully")
    print("   Total ENUMs: 19")
    print("=" * 80)


def downgrade():
    """Drop all ENUM types (alembic_version fix is permanent - not reverted)"""
    
    # NOTE: We do NOT revert the alembic_version.version_num change
    # because reverting would break the ability to store current migration names
    
    op.execute("DROP TYPE IF EXISTS wavestatus CASCADE")
    op.execute("DROP TYPE IF EXISTS versionstatus CASCADE")
    op.execute("DROP TYPE IF EXISTS transformstatus CASCADE")
    op.execute("DROP TYPE IF EXISTS transformoperationtype CASCADE")
    op.execute("DROP TYPE IF EXISTS scopetype CASCADE")
    op.execute("DROP TYPE IF EXISTS readinesscheckstatus CASCADE")
    op.execute("DROP TYPE IF EXISTS projectstatus CASCADE")
    op.execute("DROP TYPE IF EXISTS issuetype CASCADE")
    op.execute("DROP TYPE IF EXISTS issuestatus CASCADE")
    op.execute("DROP TYPE IF EXISTS issuesource CASCADE")
    op.execute("DROP TYPE IF EXISTS issueseverity CASCADE")
    op.execute("DROP TYPE IF EXISTS filetype CASCADE")
    op.execute("DROP TYPE IF EXISTS filestatus CASCADE")
    op.execute("DROP TYPE IF EXISTS decisiontype CASCADE")
    op.execute("DROP TYPE IF EXISTS decisionstatus CASCADE")
    op.execute("DROP TYPE IF EXISTS decisionimpact CASCADE")
    op.execute("DROP TYPE IF EXISTS datatype CASCADE")
    op.execute("DROP TYPE IF EXISTS commenttype CASCADE")
    op.execute("DROP TYPE IF EXISTS batchstatus CASCADE")
