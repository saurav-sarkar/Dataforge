"""
Create comprehensive file_catalog table (avoiding conflict with existing files table)

Revision ID: 20260107_0009_create_files_catalog
Revises: 20260105_0008_add_file_attribution
Create Date: 2026-01-07 16:00:00.000000

IMPORTANT: Uses 'file_catalog' table name to avoid conflict with existing 'files' table
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20260107_0009_create_files_catalog'
down_revision = '20260105_0008_add_file_attribution'
branch_labels = None
depends_on = None


def upgrade():
    """
    Create comprehensive file_catalog table with complete project context.
    
    NOTE: Using 'file_catalog' table name to coexist with existing 'files' table.
    - Existing 'files' table: Current file storage (from dataset_models.py)
    - New 'file_catalog' table: Comprehensive catalog with 100+ attributes
    """
    op.create_table(
        'file_catalog',  # ← CHANGED from 'files' to 'file_catalog'
        
        # ============================================================================
        # Primary Key
        # ============================================================================
        sa.Column('file_id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        
        # ============================================================================
        # Organizational Hierarchy (Complete Context)
        # ============================================================================
        sa.Column('project_id', postgresql.UUID(as_uuid=True), nullable=False, comment='Parent project'),
        sa.Column('project_code', sa.String(50), nullable=False, comment='Project code for quick filtering'),
        sa.Column('project_name', sa.String(200), nullable=True, comment='Denormalized project name'),
        
        sa.Column('wave_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Associated wave (if applicable)'),
        sa.Column('wave_name', sa.String(100), nullable=True, comment='Denormalized wave name'),
        sa.Column('wave_sequence', sa.Integer, nullable=True, comment='Wave sequence number'),
        
        sa.Column('operating_company_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Operating company (if applicable)'),
        sa.Column('operating_company_code', sa.String(50), nullable=True, comment='OpCo code'),
        sa.Column('operating_company_name', sa.String(200), nullable=True, comment='OpCo name'),
        
        sa.Column('batch_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Associated batch'),
        sa.Column('batch_name', sa.String(100), nullable=True, comment='Batch identifier'),
        
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Associated dataset (if file is data)'),
        sa.Column('dataset_name', sa.String(200), nullable=True, comment='Dataset name'),
        
        sa.Column('entity_type_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Entity type (Customer, Vendor, etc.)'),
        sa.Column('entity_type_name', sa.String(100), nullable=True, comment='Entity type name'),
        
        # ============================================================================
        # File Identification & Storage
        # ============================================================================
        sa.Column('original_filename', sa.String(255), nullable=False, comment='Original uploaded filename'),
        sa.Column('stored_filename', sa.String(500), nullable=False, comment='Generated unique filename'),
        sa.Column('file_path', sa.Text, nullable=False, comment='Logical file path in system'),
        sa.Column('minio_bucket', sa.String(100), nullable=False, comment='MinIO bucket name'),
        sa.Column('minio_object_key', sa.Text, nullable=False, unique=True, comment='MinIO object key (unique)'),
        sa.Column('minio_object_url', sa.Text, nullable=True, comment='Full MinIO object URL'),
        
        # ============================================================================
        # File Metadata (Technical Attributes)
        # ============================================================================
        sa.Column('file_size_bytes', sa.BigInteger, nullable=False, comment='File size in bytes'),
        sa.Column('file_size_mb', sa.Numeric(10, 2), nullable=True, comment='File size in MB (computed)'),
        sa.Column('mime_type', sa.String(100), nullable=True, comment='MIME type (e.g., text/csv)'),
        sa.Column('file_extension', sa.String(10), nullable=True, comment='File extension (e.g., .csv)'),
        sa.Column('file_encoding', sa.String(50), nullable=True, comment='Character encoding (e.g., UTF-8)'),
        sa.Column('sha256_hash', sa.String(64), nullable=False, unique=True, comment='SHA256 hash for integrity'),
        sa.Column('md5_hash', sa.String(32), nullable=True, comment='MD5 hash (optional)'),
        
        # ============================================================================
        # File Purpose & Classification
        # ============================================================================
        sa.Column('file_purpose', sa.String(100), nullable=True, comment='Purpose: source_data, template, report, etc.'),
        sa.Column('file_category', sa.String(50), nullable=True, comment='Category: master, transaction, reference'),
        sa.Column('file_type', sa.String(50), nullable=True, comment='Type: csv, excel, json, xml, pdf, image'),
        sa.Column('file_source', sa.String(100), nullable=True, comment='Source system or origin'),
        sa.Column('file_description', sa.Text, nullable=True, comment='User-provided description'),
        sa.Column('file_tags', postgresql.JSONB, nullable=True, comment='Flexible tags for categorization'),
        
        # ============================================================================
        # Data Profile (For Data Files)
        # ============================================================================
        sa.Column('record_count', sa.Integer, nullable=True, comment='Number of records in file'),
        sa.Column('column_count', sa.Integer, nullable=True, comment='Number of columns'),
        sa.Column('has_header', sa.Boolean, nullable=True, comment='Whether file has header row'),
        sa.Column('delimiter', sa.String(5), nullable=True, comment='CSV delimiter character'),
        sa.Column('sheet_name', sa.String(100), nullable=True, comment='Excel sheet name (if applicable)'),
        sa.Column('data_profile', postgresql.JSONB, nullable=True, comment='Detailed data profiling results'),
        
        # ============================================================================
        # Processing Status & Workflow
        # ============================================================================
        sa.Column('processing_status', sa.String(50), nullable=False, default='uploaded', 
                  comment='Status: uploaded, profiling, profiled, validating, validated, processing, processed, error'),
        sa.Column('processing_stage', sa.String(50), nullable=True, comment='Current processing stage'),
        sa.Column('processing_started_at', sa.TIMESTAMP(timezone=True), nullable=True, comment='When processing started'),
        sa.Column('processing_completed_at', sa.TIMESTAMP(timezone=True), nullable=True, comment='When processing completed'),
        sa.Column('processing_duration_seconds', sa.Integer, nullable=True, comment='Processing duration'),
        sa.Column('processing_error', sa.Text, nullable=True, comment='Error message if processing failed'),
        sa.Column('processing_logs', postgresql.JSONB, nullable=True, comment='Detailed processing logs'),
        
        # ============================================================================
        # Validation & Quality
        # ============================================================================
        sa.Column('is_validated', sa.Boolean, default=False, nullable=False, comment='Has file passed validation'),
        sa.Column('validation_status', sa.String(50), nullable=True, comment='Status: pending, passed, failed, partial'),
        sa.Column('validation_score', sa.Numeric(5, 2), nullable=True, comment='Validation score (0-100)'),
        sa.Column('validation_timestamp', sa.TIMESTAMP(timezone=True), nullable=True, comment='When validated'),
        sa.Column('validated_by', postgresql.UUID(as_uuid=True), nullable=True, comment='User who validated'),
        sa.Column('validation_rules_applied', postgresql.JSONB, nullable=True, comment='Validation rules applied'),
        sa.Column('validation_results', postgresql.JSONB, nullable=True, comment='Detailed validation results'),
        sa.Column('validation_errors', postgresql.JSONB, nullable=True, comment='Validation error details'),
        sa.Column('validation_warnings', postgresql.JSONB, nullable=True, comment='Validation warnings'),
        
        # ============================================================================
        # Data Quality Metrics
        # ============================================================================
        sa.Column('completeness_score', sa.Numeric(5, 2), nullable=True, comment='Completeness % (0-100)'),
        sa.Column('accuracy_score', sa.Numeric(5, 2), nullable=True, comment='Accuracy % (0-100)'),
        sa.Column('consistency_score', sa.Numeric(5, 2), nullable=True, comment='Consistency % (0-100)'),
        sa.Column('duplicate_count', sa.Integer, nullable=True, comment='Number of duplicate records'),
        sa.Column('null_count', sa.Integer, nullable=True, comment='Number of null values'),
        sa.Column('error_record_count', sa.Integer, nullable=True, comment='Number of records with errors'),
        
        # ============================================================================
        # Upload & User Context
        # ============================================================================
        sa.Column('uploaded_by', postgresql.UUID(as_uuid=True), nullable=False, comment='User who uploaded file'),
        sa.Column('uploaded_by_username', sa.String(100), nullable=True, comment='Username (denormalized)'),
        sa.Column('uploaded_by_email', sa.String(255), nullable=True, comment='User email (denormalized)'),
        sa.Column('upload_timestamp', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='When uploaded'),
        sa.Column('upload_ip_address', sa.String(45), nullable=True, comment='IP address of uploader'),
        sa.Column('upload_user_agent', sa.Text, nullable=True, comment='Browser/client user agent'),
        sa.Column('upload_session_id', sa.String(100), nullable=True, comment='Upload session identifier'),
        
        # ============================================================================
        # Access & Security
        # ============================================================================
        sa.Column('is_confidential', sa.Boolean, default=False, comment='Is file confidential'),
        sa.Column('is_pii', sa.Boolean, default=False, comment='Contains personally identifiable information'),
        sa.Column('is_encrypted', sa.Boolean, default=False, comment='Is file encrypted'),
        sa.Column('encryption_algorithm', sa.String(50), nullable=True, comment='Encryption algorithm used'),
        sa.Column('access_level', sa.String(50), nullable=True, comment='Access level: public, internal, restricted, confidential'),
        sa.Column('retention_days', sa.Integer, nullable=True, comment='Retention period in days'),
        sa.Column('expiry_date', sa.TIMESTAMP(timezone=True), nullable=True, comment='File expiry date'),
        
        # ============================================================================
        # Lineage & Relationships
        # ============================================================================
        sa.Column('parent_file_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Parent file (for versions)'),
        sa.Column('version_number', sa.Integer, default=1, comment='Version number'),
        sa.Column('is_latest_version', sa.Boolean, default=True, comment='Is this the latest version'),
        sa.Column('replaced_by_file_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Newer version file ID'),
        sa.Column('source_file_ids', postgresql.ARRAY(postgresql.UUID), nullable=True, comment='Source files (for derived files)'),
        sa.Column('lineage_path', sa.Text, nullable=True, comment='Full lineage path'),
        
        # ============================================================================
        # Business Context
        # ============================================================================
        sa.Column('business_owner', postgresql.UUID(as_uuid=True), nullable=True, comment='Business owner user ID'),
        sa.Column('business_owner_name', sa.String(200), nullable=True, comment='Business owner name'),
        sa.Column('technical_owner', postgresql.UUID(as_uuid=True), nullable=True, comment='Technical owner user ID'),
        sa.Column('technical_owner_name', sa.String(200), nullable=True, comment='Technical owner name'),
        sa.Column('data_steward', postgresql.UUID(as_uuid=True), nullable=True, comment='Data steward user ID'),
        sa.Column('data_steward_name', sa.String(200), nullable=True, comment='Data steward name'),
        
        # ============================================================================
        # Oracle Fusion Context (If applicable)
        # ============================================================================
        sa.Column('target_erp_system_id', postgresql.UUID(as_uuid=True), nullable=True, comment='Target ERP system'),
        sa.Column('target_erp_name', sa.String(100), nullable=True, comment='ERP system name'),
        sa.Column('target_module', sa.String(100), nullable=True, comment='Target ERP module'),
        sa.Column('target_object', sa.String(100), nullable=True, comment='Target ERP object/entity'),
        sa.Column('load_method', sa.String(50), nullable=True, comment='Load method: FBDI, REST, SOAP'),
        sa.Column('load_template', sa.String(200), nullable=True, comment='FBDI template or API endpoint'),
        
        # ============================================================================
        # Statistics & Metrics
        # ============================================================================
        sa.Column('download_count', sa.Integer, default=0, comment='Number of times downloaded'),
        sa.Column('last_downloaded_at', sa.TIMESTAMP(timezone=True), nullable=True, comment='Last download timestamp'),
        sa.Column('last_downloaded_by', postgresql.UUID(as_uuid=True), nullable=True, comment='Last downloader user ID'),
        sa.Column('view_count', sa.Integer, default=0, comment='Number of times viewed'),
        sa.Column('last_viewed_at', sa.TIMESTAMP(timezone=True), nullable=True, comment='Last view timestamp'),
        
        # ============================================================================
        # Custom Attributes (Extensibility)
        # ============================================================================
        sa.Column('custom_attributes', postgresql.JSONB, nullable=True, comment='Custom key-value attributes'),
        sa.Column('metadata', postgresql.JSONB, nullable=True, comment='Additional flexible metadata'),
        
        # ============================================================================
        # Audit Trail (Standard Columns)
        # ============================================================================
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()'), comment='Record creation timestamp'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=False, comment='User who created record'),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=True, onupdate=sa.text('NOW()'), comment='Last update timestamp'),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True, comment='User who last updated'),
        
        # ============================================================================
        # Soft Delete
        # ============================================================================
        sa.Column('is_deleted', sa.Boolean, default=False, nullable=False, comment='Soft delete flag'),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True, comment='Deletion timestamp'),
        sa.Column('deleted_by', postgresql.UUID(as_uuid=True), nullable=True, comment='User who deleted'),
        sa.Column('deletion_reason', sa.Text, nullable=True, comment='Reason for deletion'),
        
        # ============================================================================
        # Foreign Key Constraints (CORRECTED)
        # ============================================================================
        # CRITICAL FIX: All tables use 'id' as primary key, not specific column names
        # Changed from project_id, wave_id, etc. to 'id' to match actual schema
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name='fk_file_catalog_project'),
        sa.ForeignKeyConstraint(['wave_id'], ['waves.id'], name='fk_file_catalog_wave'),
        sa.ForeignKeyConstraint(['operating_company_id'], ['operating_companies.id'], name='fk_file_catalog_opco'),
        sa.ForeignKeyConstraint(['batch_id'], ['batches.id'], name='fk_file_catalog_batch'),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], name='fk_file_catalog_dataset'),
        sa.ForeignKeyConstraint(['entity_type_id'], ['entity_types.id'], name='fk_file_catalog_entity_type'),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name='fk_file_catalog_uploaded_by'),
        sa.ForeignKeyConstraint(['validated_by'], ['users.id'], name='fk_file_catalog_validated_by'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], name='fk_file_catalog_created_by'),
        sa.ForeignKeyConstraint(['updated_by'], ['users.id'], name='fk_file_catalog_updated_by'),
        sa.ForeignKeyConstraint(['deleted_by'], ['users.id'], name='fk_file_catalog_deleted_by'),
        sa.ForeignKeyConstraint(['parent_file_id'], ['file_catalog.file_id'], name='fk_file_catalog_parent'),
        sa.ForeignKeyConstraint(['replaced_by_file_id'], ['file_catalog.file_id'], name='fk_file_catalog_replaced_by'),
        sa.ForeignKeyConstraint(['target_erp_system_id'], ['erp_systems.id'], name='fk_file_catalog_erp_system'),
        sa.ForeignKeyConstraint(['business_owner'], ['users.id'], name='fk_file_catalog_business_owner'),
        sa.ForeignKeyConstraint(['technical_owner'], ['users.id'], name='fk_file_catalog_technical_owner'),
        sa.ForeignKeyConstraint(['data_steward'], ['users.id'], name='fk_file_catalog_data_steward'),
    )
    
    # ============================================================================
    # Indexes for Performance
    # ============================================================================
    
    # Primary access patterns
    op.create_index('idx_file_catalog_project_id', 'file_catalog', ['project_id'])
    op.create_index('idx_file_catalog_wave_id', 'file_catalog', ['wave_id'])
    op.create_index('idx_file_catalog_batch_id', 'file_catalog', ['batch_id'])
    op.create_index('idx_file_catalog_dataset_id', 'file_catalog', ['dataset_id'])
    op.create_index('idx_file_catalog_entity_type_id', 'file_catalog', ['entity_type_id'])
    
    # Status and workflow
    op.create_index('idx_file_catalog_processing_status', 'file_catalog', ['processing_status'])
    op.create_index('idx_file_catalog_validation_status', 'file_catalog', ['validation_status'])
    op.create_index('idx_file_catalog_is_validated', 'file_catalog', ['is_validated'])
    
    # User and audit
    op.create_index('idx_file_catalog_uploaded_by', 'file_catalog', ['uploaded_by'])
    op.create_index('idx_file_catalog_upload_timestamp', 'file_catalog', ['upload_timestamp'])
    op.create_index('idx_file_catalog_created_at', 'file_catalog', ['created_at'])
    
    # File identification
    op.create_index('idx_file_catalog_original_filename', 'file_catalog', ['original_filename'])
    op.create_index('idx_file_catalog_mime_type', 'file_catalog', ['mime_type'])
    op.create_index('idx_file_catalog_file_type', 'file_catalog', ['file_type'])
    
    # Soft delete and versions
    op.create_index('idx_file_catalog_is_deleted', 'file_catalog', ['is_deleted'])
    op.create_index('idx_file_catalog_is_latest_version', 'file_catalog', ['is_latest_version'])
    op.create_index('idx_file_catalog_version_number', 'file_catalog', ['version_number'])
    
    # Composite indexes for common queries
    op.create_index('idx_file_catalog_project_status', 'file_catalog', ['project_id', 'processing_status'])
    op.create_index('idx_file_catalog_project_upload', 'file_catalog', ['project_id', 'upload_timestamp'])
    op.create_index('idx_file_catalog_wave_status', 'file_catalog', ['wave_id', 'processing_status'])
    op.create_index('idx_file_catalog_active', 'file_catalog', ['is_deleted', 'is_latest_version'])
    
    # JSONB indexes for custom attributes
    op.create_index('idx_file_catalog_custom_attributes', 'file_catalog', ['custom_attributes'], postgresql_using='gin')
    op.create_index('idx_file_catalog_metadata', 'file_catalog', ['metadata'], postgresql_using='gin')
    op.create_index('idx_file_catalog_tags', 'file_catalog', ['file_tags'], postgresql_using='gin')
    
    # Full-text search on description
    op.execute("""
        CREATE INDEX idx_file_catalog_description_fts ON file_catalog 
        USING gin(to_tsvector('english', COALESCE(file_description, '')))
    """)
    
    print("✅ Created comprehensive file_catalog table with 100+ attributes")


def downgrade():
    """Drop file_catalog table."""
    op.drop_table('file_catalog')
    print("✅ Dropped file_catalog table")
