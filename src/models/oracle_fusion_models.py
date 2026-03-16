"""
Oracle Fusion Loader Database Models

SQLAlchemy 2.0 models for the Oracle Fusion Loader module.
All 8 tables for metadata-driven, distributed data loading.

File Location: src/models/oracle_fusion_models.py
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class OracleFusionEndpoint(Base):
    """
    Oracle Fusion Endpoint Configuration
    
    Stores metadata-driven configuration for Oracle Fusion endpoints.
    Supports both REST and SOAP protocols with field mapping v1 and v2.
    """
    __tablename__ = "oracle_fusion_endpoints"
    
    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    # Endpoint Identification
    endpoint_code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    endpoint_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Project Scope
    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Entity Mapping
    erp_system_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("erp_systems.id"),
        nullable=True
    )
    erp_module_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("erp_modules.id"),
        nullable=True
    )
    entity_type_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("entity_types.id"),
        nullable=True
    )
    entity_sub_type_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )
    
    # Protocol
    protocol: Mapped[str] = mapped_column(String(10), nullable=False)  # REST or SOAP
    
    # REST Configuration
    rest_endpoint_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    rest_method: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    rest_parent_endpoint_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=True
    )
    rest_parent_id_field: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # SOAP Configuration
    soap_service_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    soap_operation: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    soap_namespace: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Request/Response
    request_payload_template: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    request_headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    response_id_field: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    response_mapping: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Response capture configuration (Phase 2: defines which response fields to capture)
    response_capture_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Data Source (ClientData DB)
    clientdata_table_name: Mapped[str] = mapped_column(String(200), nullable=False)
    clientdata_schema_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        server_default="public"
    )
    
    # Field Mappings (v1 or v2)
    field_mapping_version: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        server_default="v1"
    )
    field_mappings: Mapped[dict] = mapped_column(JSONB, nullable=False)
    
    # Reference Data Joins (v2 feature)
    reference_data_joins: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Load Configuration
    batch_size: Mapped[int] = mapped_column(Integer, nullable=False, server_default="100")
    max_parallel_threads: Mapped[int] = mapped_column(Integer, nullable=False, server_default="5")
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="3")
    retry_delay_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default="5")
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default="300")
    
    # Dependencies
    depends_on_endpoint_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=True
    )
    dependency_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    dependency_field_mapping: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Load Sequence
    load_sequence: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Validation
    pre_load_validation_rules: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    post_load_validation_rules: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_test_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Discovery columns (added by migration 0033)
    discovery_run_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("discovery_runs.id", ondelete="SET NULL"),
        nullable=True
    )
    discovered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_discovered: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    # Relationships
    # NOTE: load_tables relationship removed — LoadTableDefinition is now in Client Data DB

    erp_system: Mapped[Optional["ERPSystem"]] = relationship(
        "ERPSystem",
        foreign_keys=[erp_system_id],
        lazy="joined"
    )
    erp_module: Mapped[Optional["ERPModule"]] = relationship(
        "ERPModule",
        foreign_keys=[erp_module_id],
        lazy="joined"
    )
    entity_type: Mapped[Optional["EntityType"]] = relationship(
        "EntityType",
        foreign_keys=[entity_type_id],
        lazy="joined"
    )
    project: Mapped[Optional["Project"]] = relationship(
        "Project",
        foreign_keys=[project_id],
        lazy="joined"
    )

    def __repr__(self) -> str:
        return f"<OracleFusionEndpoint(code='{self.endpoint_code}', protocol='{self.protocol}')>"


class OracleFusionSchema(Base):
    """
    Oracle Fusion Schema Extraction
    
    Stores schemas extracted from Oracle Fusion endpoints.
    Supports versioning and tracks extraction success/failure.
    """
    __tablename__ = "oracle_fusion_schemas"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    endpoint_code: Mapped[str] = mapped_column(String(100), nullable=False)
    endpoint_url: Mapped[str] = mapped_column(String(500), nullable=False)
    protocol: Mapped[str] = mapped_column(String(10), nullable=False)
    
    oracle_environment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    oracle_pod_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    extraction_method: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    raw_schema: Mapped[dict] = mapped_column(JSONB, nullable=False)
    
    fields: Mapped[dict] = mapped_column(JSONB, nullable=False)
    required_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    optional_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    nested_structures: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Phase 1: POST schema classification (fields split by insertable/updatable/readOnly)
    writable_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    updatable_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    read_only_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    sample_request_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    sample_response_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    extraction_timestamp: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    extraction_success: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    extraction_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    schema_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_latest: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Discovery column (added by migration 0033)
    discovery_run_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("discovery_runs.id", ondelete="SET NULL"),
        nullable=True
    )

    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )

    def __repr__(self) -> str:
        return f"<OracleFusionSchema(endpoint='{self.endpoint_code}', version='{self.schema_version}')>"


class OracleFusionEndpointTemplate(Base):
    """
    Oracle Fusion Endpoint Template
    
    Stores auto-generated configuration templates based on extracted schemas.
    Includes AI-suggested field mappings with confidence scores.
    """
    __tablename__ = "oracle_fusion_endpoint_templates"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    schema_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_schemas.id"),
        nullable=False
    )
    endpoint_code: Mapped[str] = mapped_column(String(100), nullable=False)
    
    suggested_field_mappings: Mapped[dict] = mapped_column(JSONB, nullable=False)
    suggested_response_mapping: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    required_source_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    optional_source_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    template_request_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    validation_rules: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    implementation_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    common_issues: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    is_recommended: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    confidence_score: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    
    generated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    generated_by: Mapped[str] = mapped_column(String(100), nullable=False, server_default="system")
    
    # Relationships
    schema: Mapped["OracleFusionSchema"] = relationship(
        "OracleFusionSchema",
        foreign_keys=[schema_id],
        lazy="joined"
    )
    
    def __repr__(self) -> str:
        return f"<OracleFusionEndpointTemplate(endpoint='{self.endpoint_code}', confidence={self.confidence_score})>"


class OracleFusionValidationIssue(Base):
    """
    Oracle Fusion Validation Issue
    
    Tracks configuration validation issues and their resolution.
    Supports auto-fix suggestions and manual resolution tracking.
    """
    __tablename__ = "oracle_fusion_validation_issues"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    endpoint_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=True
    )
    endpoint_code: Mapped[str] = mapped_column(String(100), nullable=False)
    
    validation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    
    issue_category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    
    field_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    expected_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    actual_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    clientdata_table_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_field_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    suggested_fix: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    auto_fixable: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    
    test_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    test_response: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    issue_status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="open")
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    resolved_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    detected_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    detected_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Relationships
    endpoint: Mapped[Optional["OracleFusionEndpoint"]] = relationship(
        "OracleFusionEndpoint",
        foreign_keys=[endpoint_id],
        lazy="joined"
    )
    
    def __repr__(self) -> str:
        return f"<OracleFusionValidationIssue(endpoint='{self.endpoint_code}', severity='{self.severity}')>"


class OracleFusionEndpointTest(Base):
    """
    Oracle Fusion Endpoint Test
    
    Stores endpoint test results with rollback tracking.
    Supports pre-production testing with auto-rollback.
    """
    __tablename__ = "oracle_fusion_endpoint_tests"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    endpoint_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=True
    )
    endpoint_code: Mapped[str] = mapped_column(String(100), nullable=False)
    
    test_type: Mapped[str] = mapped_column(String(50), nullable=False)
    test_environment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    test_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    test_headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    execution_duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    test_status: Mapped[str] = mapped_column(String(50), nullable=False)
    
    http_status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_body: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    response_headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    validations_passed: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    validations_failed: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    error_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    oracle_ids_captured: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    rollback_required: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    rollback_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    rollback_details: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    initiated_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    
    # Relationships
    endpoint: Mapped[Optional["OracleFusionEndpoint"]] = relationship(
        "OracleFusionEndpoint",
        foreign_keys=[endpoint_id],
        lazy="joined"
    )
    
    def __repr__(self) -> str:
        return f"<OracleFusionEndpointTest(endpoint='{self.endpoint_code}', status='{self.test_status}')>"


class OracleFusionLoadExecution(Base):
    """
    Oracle Fusion Load Execution
    
    Tracks data load execution metadata and statistics.
    Supports Celery distributed processing with complete audit trail.
    """
    __tablename__ = "oracle_fusion_load_executions"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    endpoint_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=False
    )
    dataset_version_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("dataset_versions.id"),
        nullable=True
    )
    load_file_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )

    # Tracking columns (Phase 5B stabilization)
    load_table_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    mapping_id: Mapped[Optional[UUID]] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    record_filter: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id"),
        nullable=True
    )
    batch_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("batches.id"),
        nullable=True
    )
    execution_mode: Mapped[str] = mapped_column(String(50), nullable=False, server_default="serial")
    thread_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    
    oracle_environment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    oracle_pod_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    oracle_username: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="pending")
    
    total_records: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    records_processed: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    records_succeeded: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    records_failed: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    records_skipped: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    oracle_job_ids: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    success_details: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    error_summary: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    celery_worker_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    initiated_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )
    
    # Relationships
    endpoint: Mapped["OracleFusionEndpoint"] = relationship(
        "OracleFusionEndpoint",
        foreign_keys=[endpoint_id],
        lazy="joined"
    )
    dataset_version: Mapped[Optional["DatasetVersion"]] = relationship(
        "DatasetVersion",
        foreign_keys=[dataset_version_id],
        lazy="joined"
    )
    project: Mapped[Optional["Project"]] = relationship(
        "Project",
        foreign_keys=[project_id],
        lazy="joined"
    )
    batch: Mapped[Optional["Batch"]] = relationship(
        "Batch",
        foreign_keys=[batch_id],
        lazy="joined"
    )
    
    def __repr__(self) -> str:
        return f"<OracleFusionLoadExecution(endpoint='{self.endpoint_id}', status='{self.status}')>"


class OracleFusionLoadDetail(Base):
    """
    Oracle Fusion Load Detail
    
    Stores record-level load details for complete audit trail.
    Tracks individual record processing with retry support.
    """
    __tablename__ = "oracle_fusion_load_details"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    execution_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_load_executions.id"),
        nullable=False
    )
    endpoint_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_endpoints.id"),
        nullable=False
    )
    
    source_record_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_row_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    request_payload: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    request_headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    response_status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_body: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    response_headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    oracle_ids_captured: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    load_status: Mapped[str] = mapped_column(String(50), nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    last_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    processing_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )
    
    # Relationships
    execution: Mapped["OracleFusionLoadExecution"] = relationship(
        "OracleFusionLoadExecution",
        foreign_keys=[execution_id],
        lazy="joined"
    )
    endpoint: Mapped["OracleFusionEndpoint"] = relationship(
        "OracleFusionEndpoint",
        foreign_keys=[endpoint_id],
        lazy="joined"
    )
    
    def __repr__(self) -> str:
        return f"<OracleFusionLoadDetail(execution='{self.execution_id}', status='{self.load_status}')>"


class OracleFusionReferenceData(Base):
    """
    Oracle Fusion Reference Data
    
    Stores Oracle IDs captured during data loads.
    Supports cross-entity lookups and reference data management.
    """
    __tablename__ = "oracle_fusion_reference_data"
    
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )
    
    endpoint_code: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    
    source_record_id: Mapped[str] = mapped_column(String(200), nullable=False)
    source_system_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Core Oracle IDs
    oracle_party_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_supplier_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_customer_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_site_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_address_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_contact_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_bank_account_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    # v2 enhancements
    oracle_party_name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    oracle_party_number: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_account_number: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_all_ids: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("projects.id"),
        nullable=True
    )
    load_execution_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("oracle_fusion_load_executions.id"),
        nullable=True
    )
    
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("NOW()"),
        onupdate=text("NOW()")
    )
    
    # Relationships
    project: Mapped[Optional["Project"]] = relationship(
        "Project",
        foreign_keys=[project_id],
        lazy="joined"
    )
    load_execution: Mapped[Optional["OracleFusionLoadExecution"]] = relationship(
        "OracleFusionLoadExecution",
        foreign_keys=[load_execution_id],
        lazy="joined"
    )
    
    def __repr__(self) -> str:
        return f"<OracleFusionReferenceData(endpoint='{self.endpoint_code}', source_id='{self.source_record_id}')>"
