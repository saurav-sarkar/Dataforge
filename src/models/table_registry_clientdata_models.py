"""
Table Registry Models — Client Data DB

These 5 models live in the Client Data database (ClientDataBase).
Cross-database FK constraints to Platform DB tables are replaced
with plain UUID columns; referential integrity is enforced in the
service layer via cross_db_validation helpers.

Internal FKs (within Client Data DB) are preserved.

File Location: src/models/table_registry_clientdata_models.py
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import ClientDataBase


# =============================================================================
# TABLE DEFINITION MODELS
# =============================================================================

class SourceTableDefinition(ClientDataBase):
    """
    Source Table Definition — stored in Client Data DB.

    Defines the structure of source data tables (client-provided data).
    Captures column metadata, data types, and validation rules.
    """
    __tablename__ = "source_table_definitions"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Project Association (cross-DB UUID — no FK constraint)
    project_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )

    # Table Identification
    table_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Entity Classification (cross-DB UUID — no FK constraint)
    entity_type_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        comment="Entity type this mapping is for (CUSTOMER, SUPPLIER, etc.)"
    )

    # Schema Definition (extracted from uploaded file)
    column_definitions: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Data Statistics
    total_columns: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    sample_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    row_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Source File Reference (cross-DB UUID — no FK constraint)
    file_catalog_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )

    # Version Control
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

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

    # Relationships (internal to Client Data DB only)
    mappings: Mapped[List["SourceToLoadMapping"]] = relationship(
        "SourceToLoadMapping", back_populates="source_table", lazy="dynamic"
    )

    # Indexes
    __table_args__ = (
        Index('ix_source_table_project_name', 'project_id', 'table_name'),
    )

    def __repr__(self) -> str:
        return f"<SourceTableDefinition(name='{self.table_name}', project='{self.project_id}')>"


class LoadTableDefinition(ClientDataBase):
    """
    Load Table Definition — stored in Client Data DB.

    Defines Oracle Fusion target table structures.
    Maps to Oracle Fusion endpoints and their expected field formats.
    """
    __tablename__ = "load_table_definitions"
    __table_args__ = (
        UniqueConstraint('project_id', 'table_name', name='uq_load_table_project_name'),
        Index('ix_load_table_project_name', 'project_id', 'table_name'),
    )

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Project Association (cross-DB UUID — no FK constraint)
    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )

    # Oracle Fusion Endpoint Association (cross-DB UUID — no FK constraint)
    endpoint_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )

    # Table Identification
    table_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Oracle Fusion Details
    oracle_object_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_api_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Schema Definition
    column_definitions: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Required Fields
    required_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Reference Data Dependencies
    reference_data_requirements: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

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

    # Relationships (internal to Client Data DB only)
    mappings: Mapped[List["SourceToLoadMapping"]] = relationship(
        "SourceToLoadMapping", back_populates="load_table", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<LoadTableDefinition(name='{self.table_name}')>"


class ReferenceTableDefinition(ClientDataBase):
    """
    Reference Table Definition — stored in Client Data DB.

    Defines reference/lookup data tables (countries, currencies, etc.).
    Used for data validation and enrichment during transformations.
    Also stores promoted Oracle data tables from the Data Viewer flow.
    """
    __tablename__ = "reference_table_definitions"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Table Identification
    table_name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Reference Type (oracle_data, lookup, etc.)
    reference_type: Mapped[str] = mapped_column(String(100), nullable=False, server_default="oracle_data")

    # Source identification
    source_object_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Oracle Source (if extracted from Oracle)
    oracle_lookup_type: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    oracle_set_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    oracle_api_config_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )

    # Project scope (cross-DB UUID — no FK constraint)
    project_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )

    # Schema Definition
    column_definitions: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # Key Columns (for lookups)
    key_columns: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True, server_default=text("'[]'::jsonb"))

    # Data statistics
    column_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Extraction metadata
    extraction_status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="pending")
    extraction_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_query: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extraction_filters: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    extraction_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    last_extracted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    table_version: Mapped[str] = mapped_column(String(50), nullable=False, server_default="v1")

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Last Sync (if from Oracle)
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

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

    def __repr__(self) -> str:
        return f"<ReferenceTableDefinition(name='{self.table_name}', type='{self.reference_type}')>"


# =============================================================================
# MAPPING MODELS
# =============================================================================

class SourceToLoadMapping(ClientDataBase):
    """
    Source to Load Table Mapping — stored in Client Data DB.

    Maps source tables to Oracle Fusion load tables.
    Defines the transformation relationship between source and target.

    Cross-DB references (project_id, entity_type_id, erp_module_id,
    operating_company_id, current_version_id) are plain UUID columns.
    """
    __tablename__ = "source_to_load_mappings"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Project Association (cross-DB UUID — no FK constraint)
    project_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False
    )

    # Source and Target (internal FKs — same DB)
    source_table_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("source_table_definitions.id"),
        nullable=False
    )
    load_table_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("load_table_definitions.id"),
        nullable=False
    )

    # Mapping Name
    mapping_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Status
    mapping_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="draft"
    )

    # Project Attributes — cross-DB UUIDs (no FK constraints)
    entity_type_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True
    )
    erp_module_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        comment="ERP module this mapping belongs to (AP, AR, GL, etc.)"
    )
    operating_company_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        comment="Operating company scope"
    )

    # Version tracking (cross-DB UUID — no FK constraint)
    current_version_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        comment="Current active version of this mapping (mapping_versions in Platform DB)"
    )

    current_version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="1",
        comment="Current version number"
    )

    # Approval workflow
    approval_workflow_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=True,
        comment="Override approval rule for this specific mapping"
    )
    requires_approval: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
        comment="Whether this mapping requires approval before activation"
    )

    # Completeness Tracking
    total_target_fields: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    mapped_fields_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    mapping_percentage: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    # Multi-Source: additional source tables beyond the primary
    additional_source_table_ids: Mapped[Optional[list]] = mapped_column(
        JSONB, nullable=True, server_default=text("'[]'::jsonb"),
        comment="List of additional source_table_definition UUIDs for multi-source mappings"
    )

    # Multi-Reference: explicitly associated reference tables
    reference_table_ids: Mapped[Optional[list]] = mapped_column(
        JSONB, nullable=True, server_default=text("'[]'::jsonb"),
        comment="List of reference_table_definition UUIDs explicitly associated with this mapping"
    )

    # AI Assistance
    ai_suggested: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    ai_confidence_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Version Control
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    # Audit
    created_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    approved_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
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

    # Relationships (internal to Client Data DB only)
    source_table: Mapped["SourceTableDefinition"] = relationship(
        "SourceTableDefinition", back_populates="mappings"
    )
    load_table: Mapped["LoadTableDefinition"] = relationship(
        "LoadTableDefinition", back_populates="mappings"
    )
    field_mappings: Mapped[List["FieldMappingDetail"]] = relationship(
        "FieldMappingDetail", back_populates="table_mapping", lazy="dynamic",
        cascade="all, delete-orphan"
    )

    # Indexes
    __table_args__ = (
        Index('ix_mapping_project_status', 'project_id', 'mapping_status'),
        Index('ix_mapping_entity_type', 'entity_type_id'),
        Index('ix_mapping_erp_module', 'erp_module_id'),
        Index('ix_mapping_opco', 'operating_company_id'),
    )

    def __repr__(self) -> str:
        return f"<SourceToLoadMapping(name='{self.mapping_name}', status='{self.mapping_status}')>"


class FieldMappingDetail(ClientDataBase):
    """
    Field Mapping Detail — stored in Client Data DB.

    Defines individual field-level mappings within a table mapping.
    Supports direct mapping, transformations, and reference lookups.
    All FKs are internal to Client Data DB.
    """
    __tablename__ = "field_mapping_details"

    # Primary Key
    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Parent Mapping (internal FK — same DB)
    table_mapping_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("source_to_load_mappings.id"),
        nullable=False
    )

    # Target Field (Oracle Fusion)
    target_field_name: Mapped[str] = mapped_column(String(200), nullable=False)
    target_field_type: Mapped[str] = mapped_column(String(50), nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Mapping Type
    mapping_type: Mapped[str] = mapped_column(String(50), nullable=False)

    # Source Field(s)
    source_field_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    source_fields: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Transformation
    transformation_rule: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Reference Lookup (internal FK — same DB)
    reference_table_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("reference_table_definitions.id"),
        nullable=True
    )
    lookup_config: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Constant Value
    constant_value: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Default Value (if source is null)
    default_value: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # AI Assistance
    ai_suggested: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    ai_confidence: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ai_reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Validation
    validation_rules: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Status
    is_mapped: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_validated: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    # Audit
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

    # Relationships (internal to Client Data DB only)
    table_mapping: Mapped["SourceToLoadMapping"] = relationship(
        "SourceToLoadMapping", back_populates="field_mappings"
    )
    reference_table: Mapped[Optional["ReferenceTableDefinition"]] = relationship(
        "ReferenceTableDefinition", lazy="joined"
    )

    # Indexes
    __table_args__ = (
        Index('ix_field_mapping_target', 'table_mapping_id', 'target_field_name'),
    )

    def __repr__(self) -> str:
        return f"<FieldMappingDetail(target='{self.target_field_name}', type='{self.mapping_type}')>"
