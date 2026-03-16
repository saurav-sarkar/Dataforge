"""DataForge AI - Core Platform and Configuration

Revision ID: 20260102_0001_core_platform_v1
Revises: 20260102_0000_enum_types_v1
Create Date: 2026-01-02 00:00:00

ERP systems, modules, entity types, projects, waves, operating companies
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '20260102_0001_core_platform_v1'
down_revision = '20260102_0000_enum_types_v1'
branch_labels = None
depends_on = None


def upgrade():
    """Create core platform and configuration"""
    
    print("=" * 80)
    print("🚀 DataForge AI - Core Platform and Configuration")
    print("=" * 80)
    
    
    # ========================================================================
    # Create tables and indexes
    # ========================================================================
    
    op.execute("""
CREATE TABLE erp_systems (
    system_code character varying(50) NOT NULL,
    system_name character varying(255) NOT NULL,
    vendor character varying(100) NOT NULL,
    version character varying(50),
    description text,
    supports_fbdi bool NOT NULL,
    supports_rest_api bool NOT NULL,
    supports_soap_api bool NOT NULL,
    is_active bool NOT NULL,
    is_supported bool NOT NULL,
    documentation_url character varying(500),
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE INDEX idx_erp_systems_active ON public.erp_systems USING btree (is_active);
    """)
    
    op.execute("""
CREATE INDEX ix_erp_systems_created_at ON public.erp_systems USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_erp_systems_updated_at ON public.erp_systems USING btree (updated_at);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_erp_systems_system_code ON public.erp_systems USING btree (system_code);
    """)
    
    op.execute("""
CREATE INDEX idx_erp_systems_supported ON public.erp_systems USING btree (is_supported);
    """)
    
    op.execute("""
CREATE TABLE erp_modules (
    erp_system_id uuid NOT NULL,
    parent_module_id uuid,
    module_code character varying(50) NOT NULL,
    module_name character varying(255) NOT NULL,
    functional_area character varying(100),
    sub_area character varying(100),
    level int4 NOT NULL,
    description text,
    is_active bool NOT NULL,
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_module_code_per_system ON public.erp_modules USING btree (erp_system_id, module_code);
    """)
    
    op.execute("""
CREATE INDEX ix_erp_modules_updated_at ON public.erp_modules USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX idx_erp_modules_functional_area ON public.erp_modules USING btree (functional_area);
    """)
    
    op.execute("""
CREATE INDEX ix_erp_modules_erp_system_id ON public.erp_modules USING btree (erp_system_id);
    """)
    
    op.execute("""
CREATE INDEX ix_erp_modules_parent_module_id ON public.erp_modules USING btree (parent_module_id);
    """)
    
    op.execute("""
CREATE INDEX ix_erp_modules_created_at ON public.erp_modules USING btree (created_at);
    """)
    
    op.execute("""
CREATE TABLE entity_types (
    erp_module_id uuid,
    parent_entity_type_id uuid,
    entity_code character varying(100) NOT NULL,
    entity_name character varying(255) NOT NULL,
    category character varying(100),
    domain character varying(100),
    level int4 NOT NULL,
    is_standalone bool NOT NULL,
    description text,
    erp_object_name character varying(255),
    fbdi_template_name character varying(255),
    api_endpoint character varying(500),
    expected_row_count_range character varying(50),
    typical_columns json,
    required_columns json,
    is_active bool NOT NULL,
    is_system_defined bool NOT NULL,
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid,
    default_load_method character varying(50),
    supported_load_methods json,
    load_method_configs json
);
    """)
    
    op.execute("""
CREATE INDEX idx_entity_types_system_defined ON public.entity_types USING btree (is_system_defined);
    """)
    
    op.execute("""
CREATE INDEX idx_entity_types_level ON public.entity_types USING btree (level);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_types_parent_entity_type_id ON public.entity_types USING btree (parent_entity_type_id);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_types_created_at ON public.entity_types USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_entity_types_category ON public.entity_types USING btree (category);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_types_erp_module_id ON public.entity_types USING btree (erp_module_id);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_entity_types_entity_code ON public.entity_types USING btree (entity_code);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_types_updated_by ON public.entity_types USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_entity_types_domain ON public.entity_types USING btree (domain);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_types_created_by ON public.entity_types USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_entity_types_updated_at ON public.entity_types USING btree (updated_at);
    """)
    
    op.execute("""
CREATE TABLE projects (
    project_code character varying(50) NOT NULL,
    project_name character varying(255) NOT NULL,
    client_name character varying(255),
    description text,
    target_system character varying(100),
    go_live_date date,
    status projectstatus NOT NULL,
    completion_notes text,
    completed_at timestamptz,
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE INDEX ix_projects_created_by ON public.projects USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_projects_created_at ON public.projects USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_projects_status ON public.projects USING btree (status);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX ix_projects_project_code ON public.projects USING btree (project_code);
    """)
    
    op.execute("""
CREATE INDEX ix_projects_updated_at ON public.projects USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_projects_updated_by ON public.projects USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_projects_client ON public.projects USING btree (client_name);
    """)
    
    op.execute("""
CREATE TABLE waves (
    project_id uuid NOT NULL,
    wave_code character varying(50) NOT NULL,
    wave_name character varying(255) NOT NULL,
    wave_number int4 NOT NULL,
    description text,
    planned_start_date date,
    planned_end_date date,
    actual_start_date date,
    actual_end_date date,
    status wavestatus NOT NULL,
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_wave_code_per_project ON public.waves USING btree (project_id, wave_code);
    """)
    
    op.execute("""
CREATE INDEX idx_waves_status ON public.waves USING btree (status);
    """)
    
    op.execute("""
CREATE INDEX ix_waves_updated_at ON public.waves USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_waves_created_at ON public.waves USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX ix_waves_project_id ON public.waves USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_waves_updated_by ON public.waves USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX ix_waves_created_by ON public.waves USING btree (created_by);
    """)
    
    op.execute("""
CREATE TABLE operating_companies (
    project_id uuid NOT NULL,
    parent_opco_id uuid,
    opco_code character varying(50) NOT NULL,
    opco_name character varying(255) NOT NULL,
    short_name character varying(100),
    legal_entity_name character varying(255),
    country character varying(100),
    region character varying(100),
    currency character varying(10),
    level int4 NOT NULL,
    path character varying(500),
    is_active bool NOT NULL,
    business_unit character varying(100),
    ledger_name character varying(100),
    metadata json,
    id uuid PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid,
    updated_by uuid
);
    """)
    
    op.execute("""
CREATE UNIQUE INDEX uq_opco_code_per_project ON public.operating_companies USING btree (project_id, opco_code);
    """)
    
    op.execute("""
CREATE INDEX ix_operating_companies_parent_opco_id ON public.operating_companies USING btree (parent_opco_id);
    """)
    
    op.execute("""
CREATE INDEX ix_operating_companies_updated_at ON public.operating_companies USING btree (updated_at);
    """)
    
    op.execute("""
CREATE INDEX ix_operating_companies_project_id ON public.operating_companies USING btree (project_id);
    """)
    
    op.execute("""
CREATE INDEX ix_operating_companies_created_at ON public.operating_companies USING btree (created_at);
    """)
    
    op.execute("""
CREATE INDEX idx_operating_companies_level ON public.operating_companies USING btree (level);
    """)
    
    op.execute("""
CREATE INDEX ix_operating_companies_created_by ON public.operating_companies USING btree (created_by);
    """)
    
    op.execute("""
CREATE INDEX ix_operating_companies_updated_by ON public.operating_companies USING btree (updated_by);
    """)
    
    op.execute("""
CREATE INDEX idx_operating_companies_active ON public.operating_companies USING btree (is_active);
    """)
    
    print("✅ Core Platform and Configuration created successfully")
    print(f"   Tables: 6")
    print(f"   ENUMs: 0")


def downgrade():
    """Drop core platform and configuration"""
    
    op.execute("DROP TABLE IF EXISTS operating_companies CASCADE")
    op.execute("DROP TABLE IF EXISTS waves CASCADE")
    op.execute("DROP TABLE IF EXISTS projects CASCADE")
    op.execute("DROP TABLE IF EXISTS entity_types CASCADE")
    op.execute("DROP TABLE IF EXISTS erp_modules CASCADE")
    op.execute("DROP TABLE IF EXISTS erp_systems CASCADE")
