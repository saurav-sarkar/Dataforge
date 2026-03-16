"""
Oracle Integration Models
SQLAlchemy models for Oracle Fusion Cloud integration
"""
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Text,
    ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from src.models.base import Base


class OracleAPIConfig(Base):
    """
    Oracle API Configuration
    Stores Oracle Fusion Cloud REST API connection and authentication details
    """
    __tablename__ = 'oracle_api_configs'
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    config_name = Column(String(200), nullable=False)

    # Project Scope
    project_id = Column(UUID(as_uuid=True), ForeignKey('projects.id', ondelete='SET NULL'), nullable=True, index=True)
    
    # Oracle Versioning (CRITICAL - Two separate fields)
    oracle_cloud_version = Column(String(50), nullable=False, comment='Oracle Cloud Version (R13, 23A, 23B, 23C, 24A)')
    rest_api_version = Column(String(50), nullable=True, comment='REST API Version (11.13.18.05, 12.0.0.0, 20.1.0.0)')
    
    # Instance Details
    instance_url = Column(String(500), nullable=False, comment='Oracle Cloud instance URL')
    environment = Column(String(50), nullable=False, comment='DEV, UAT, PROD')
    pod_name = Column(String(100), nullable=True, comment='US2, EMEA, APAC')
    
    # Authentication
    auth_type = Column(String(50), nullable=False, comment='OAUTH, BASIC, TOKEN')
    auth_url = Column(String(500), nullable=True, comment='Token endpoint URL')
    client_id = Column(String(200), nullable=True)
    client_secret_encrypted = Column(String(500), nullable=True, comment='Encrypted client secret')
    username = Column(String(200), nullable=True)
    password_encrypted = Column(String(500), nullable=True, comment='Encrypted password')
    scope = Column(String(200), nullable=True, comment='OAuth scope')
    token_expiry_seconds = Column(Integer, default=3600)
    
    # Entity & API Configuration
    entity_type = Column(String(100), nullable=True, comment='SUPPLIER, CUSTOMER, ITEM, INVOICE')
    sub_entity_type = Column(String(100), nullable=True, comment='SITE, CONTACT, BANK_ACCOUNT')
    api_base_path = Column(String(500), nullable=True, comment='/fscmRestApi/resources')
    api_version_path = Column(String(100), nullable=True, comment='API version from rest_api_version')
    api_entity_path = Column(String(200), nullable=True, comment='/suppliers, /purchaseOrders')
    
    # API Details
    http_method = Column(String(10), nullable=False, default='POST')
    content_type = Column(String(100), default='application/json')
    accept_header = Column(String(100), default='application/json')
    
    # Batch & Pagination
    supports_batch = Column(Boolean, default=False)
    max_batch_size = Column(Integer, default=100)
    supports_pagination = Column(Boolean, default=True)
    page_size = Column(Integer, default=50)
    
    # Oracle-Specific Settings
    supports_merge = Column(Boolean, default=False)
    supports_delete = Column(Boolean, default=False)
    requires_finder = Column(Boolean, default=False)
    finder_name = Column(String(100), nullable=True)
    
    # Error Handling
    max_retries = Column(Integer, default=3)
    retry_delay_seconds = Column(Integer, default=5)
    timeout_seconds = Column(Integer, default=120)
    
    # Metadata & Versioning
    api_documentation_url = Column(String(500), nullable=True)
    api_release_notes_url = Column(String(500), nullable=True)
    last_tested_at = Column(DateTime, nullable=True)
    last_test_status = Column(String(50), nullable=True)
    last_test_message = Column(Text, nullable=True)
    
    # Audit Fields
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(String(100), nullable=False)
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    updated_by = Column(String(100), nullable=False)
    
    # Relationships
    templates = relationship("OraclePayloadTemplate", back_populates="oracle_config", cascade="all, delete-orphan")
    load_jobs = relationship("OracleLoadJob", back_populates="oracle_config", cascade="all, delete-orphan")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('entity_type', 'environment', 'oracle_cloud_version', 'rest_api_version', 
                        name='uq_oracle_config_entity_env_version'),
        Index('idx_oracle_configs_entity', 'entity_type'),
        Index('idx_oracle_configs_environment', 'environment'),
        Index('idx_oracle_configs_active', 'is_active'),
        Index('idx_oracle_configs_cloud_version', 'oracle_cloud_version'),
        Index('idx_oracle_configs_api_version', 'rest_api_version'),
    )
    
    def __repr__(self):
        return f"<OracleAPIConfig(id={self.id}, name='{self.config_name}', entity='{self.entity_type}', env='{self.environment}')>"


class OraclePayloadTemplate(Base):
    """
    Oracle Payload Template
    JSON templates for transforming CSV data to Oracle REST API payloads
    """
    __tablename__ = 'oracle_payload_templates'
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_name = Column(String(200), nullable=False)
    oracle_api_config_id = Column(UUID(as_uuid=True), ForeignKey('oracle_api_configs.id'), nullable=False)
    
    # Version Tracking (denormalized for quick filtering)
    oracle_cloud_version = Column(String(50), nullable=False)
    rest_api_version = Column(String(50), nullable=False)
    
    # Entity Hierarchy
    entity_type = Column(String(100), nullable=False)
    sub_entity_type = Column(String(100), nullable=True)
    
    # Payload Structure
    payload_template = Column(JSONB, nullable=False, comment='Oracle JSON payload template')
    sample_payload = Column(JSONB, nullable=True, comment='Example filled payload')
    
    # Field Mappings
    field_mappings = Column(JSONB, nullable=False, comment='CSV column to Oracle JSON path mappings')
    
    # Validation
    required_fields = Column(ARRAY(Text), nullable=False)
    optional_fields = Column(ARRAY(Text), nullable=True)
    conditional_fields = Column(JSONB, nullable=True, comment='Fields required based on conditions')
    default_values = Column(JSONB, nullable=True)
    
    # Oracle-Specific Rules
    field_max_lengths = Column(JSONB, nullable=True, comment='Oracle field size limits')
    field_data_types = Column(JSONB, nullable=True, comment='Expected data types')
    value_set_validations = Column(JSONB, nullable=True, comment='Valid values per field')
    
    # Compatibility
    min_api_version = Column(String(50), nullable=True)
    max_api_version = Column(String(50), nullable=True)
    deprecated_fields = Column(ARRAY(Text), nullable=True)
    new_fields_in_version = Column(JSONB, nullable=True)
    
    # Template Metadata
    description = Column(Text, nullable=True)
    documentation_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Audit
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(String(100), nullable=False)
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())
    updated_by = Column(String(100), nullable=False)
    
    # Relationships
    oracle_config = relationship("OracleAPIConfig", back_populates="templates")
    load_jobs = relationship("OracleLoadJob", back_populates="template")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('entity_type', 'oracle_cloud_version', 'rest_api_version', 'template_name',
                        name='uq_template_entity_version_name'),
        Index('idx_oracle_templates_entity', 'entity_type'),
        Index('idx_oracle_templates_config', 'oracle_api_config_id'),
        Index('idx_oracle_templates_active', 'is_active'),
        Index('idx_oracle_templates_cloud_version', 'oracle_cloud_version'),
    )
    
    def __repr__(self):
        return f"<OraclePayloadTemplate(id={self.id}, name='{self.template_name}', entity='{self.entity_type}')>"


class OracleLoadJob(Base):
    """
    Oracle Load Job
    Tracks data load jobs submitted to Oracle Fusion Cloud
    """
    __tablename__ = 'oracle_load_jobs'
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_name = Column(String(200), nullable=True)
    project_id = Column(UUID(as_uuid=True), ForeignKey('projects.id'), nullable=True)
    wave_id = Column(UUID(as_uuid=True), ForeignKey('waves.id'), nullable=True)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey('datasets.id'), nullable=True)
    oracle_api_config_id = Column(UUID(as_uuid=True), ForeignKey('oracle_api_configs.id'), nullable=False)
    oracle_template_id = Column(UUID(as_uuid=True), ForeignKey('oracle_payload_templates.id'), nullable=True)
    
    # Job Details
    job_type = Column(String(50), nullable=True, comment='SUPPLIER, CUSTOMER, ITEM, INVOICE')
    load_mode = Column(String(50), nullable=True, comment='INSERT, UPDATE, UPSERT')
    batch_number = Column(Integer, nullable=True)
    
    # Payload
    payload_json = Column(JSONB, nullable=True, comment='JSON sent to Oracle')
    payload_size_kb = Column(Integer, nullable=True)
    record_count = Column(Integer, nullable=True)
    
    # Execution
    status = Column(String(50), nullable=True, comment='PENDING, IN_PROGRESS, SUCCESS, FAILED')
    submitted_at = Column(DateTime, nullable=True)
    submitted_by = Column(String(100), nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Oracle Response
    oracle_job_id = Column(String(200), nullable=True, comment='Oracle import job ID')
    oracle_request_id = Column(String(200), nullable=True)
    oracle_response = Column(JSONB, nullable=True)
    
    # Results
    records_submitted = Column(Integer, nullable=True)
    records_loaded = Column(Integer, nullable=True)
    records_failed = Column(Integer, nullable=True)
    error_count = Column(Integer, nullable=True)
    error_details = Column(JSONB, nullable=True)
    
    # Audit
    created_at = Column(DateTime, nullable=False, default=func.now())
    created_by = Column(String(100), nullable=False)
    
    # Relationships
    oracle_config = relationship("OracleAPIConfig", back_populates="load_jobs")
    template = relationship("OraclePayloadTemplate", back_populates="load_jobs")
    load_results = relationship("OracleLoadResult", back_populates="load_job", cascade="all, delete-orphan")
    reconciliations = relationship("Reconciliation", back_populates="load_job", cascade="all, delete-orphan")
    
    # Note: project, wave, dataset relationships defined in their respective models
    
    # Constraints
    __table_args__ = (
        Index('idx_oracle_jobs_project', 'project_id'),
        Index('idx_oracle_jobs_wave', 'wave_id'),
        Index('idx_oracle_jobs_dataset', 'dataset_id'),
        Index('idx_oracle_jobs_config', 'oracle_api_config_id'),
        Index('idx_oracle_jobs_status', 'status'),
        Index('idx_oracle_jobs_submitted_at', 'submitted_at'),
        Index('idx_oracle_jobs_oracle_job_id', 'oracle_job_id'),
    )
    
    def __repr__(self):
        return f"<OracleLoadJob(id={self.id}, name='{self.job_name}', status='{self.status}')>"


class OracleLoadResult(Base):
    """
    Oracle Load Result
    Individual record results from Oracle load jobs
    """
    __tablename__ = 'oracle_load_results'
    
    # Primary Key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    load_job_id = Column(UUID(as_uuid=True), ForeignKey('oracle_load_jobs.id', ondelete='CASCADE'), nullable=False)
    
    # Record Details
    source_row_number = Column(Integer, nullable=True)
    source_record_id = Column(String(200), nullable=True)
    entity_type = Column(String(100), nullable=True)
    
    # Oracle Details
    oracle_object_id = Column(String(200), nullable=True, comment='Oracle-generated ID')
    oracle_object_number = Column(String(200), nullable=True, comment='Oracle business key')
    
    # Status
    load_status = Column(String(50), nullable=True, comment='SUCCESS, FAILED, WARNING')
    error_message = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True)
    
    # Reconciliation
    reconciled = Column(Boolean, default=False)
    reconciled_at = Column(DateTime, nullable=True)
    reconciled_by = Column(String(100), nullable=True)
    
    # Audit
    created_at = Column(DateTime, nullable=False, default=func.now())
    
    # Relationships
    load_job = relationship("OracleLoadJob", back_populates="load_results")
    
    # Constraints
    __table_args__ = (
        Index('idx_oracle_results_job', 'load_job_id'),
        Index('idx_oracle_results_status', 'load_status'),
        Index('idx_oracle_results_source_row', 'source_row_number'),
        Index('idx_oracle_results_oracle_id', 'oracle_object_id'),
        Index('idx_oracle_results_reconciled', 'reconciled'),
    )
    
    def __repr__(self):
        return f"<OracleLoadResult(id={self.id}, job_id={self.load_job_id}, status='{self.load_status}')>"
