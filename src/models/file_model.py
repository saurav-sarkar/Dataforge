"""
File model for comprehensive file catalog

IMPORTANT: This model uses 'file_catalog' table to avoid conflict with existing 'files' table.
- Legacy 'files' table: From dataset_models.py (File model)
- New 'file_catalog' table: This model (FileCatalog)

This model represents the central files catalog with complete organizational
hierarchy and governance metadata.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Column, String, Integer, BigInteger, Boolean, Text, 
    TIMESTAMP, Numeric, ForeignKey, ARRAY
)
from sqlalchemy.dialects.postgresql import UUID as PostgreSQL_UUID, JSONB
from sqlalchemy.orm import relationship

from src.models.base import Base


class FileCatalog(Base):
    """
    Comprehensive file catalog model.
    
    IMPORTANT: Uses 'file_catalog' table to avoid conflict with existing 'files' table.
    
    Central repository for all files in the system with complete context:
    - Organizational hierarchy (Project → Wave → OpCo → Batch → Dataset)
    - File identification and storage details
    - Processing status and workflow
    - Validation and quality metrics
    - Audit trail and lineage
    - Business context and governance
    
    Coexists with legacy 'files' table (from dataset_models.py).
    """
    
    __tablename__ = 'file_catalog'  # ← CHANGED from 'files' to 'file_catalog'
    
    # ============================================================================
    # Primary Key
    # ============================================================================
    file_id = Column(PostgreSQL_UUID(as_uuid=True), primary_key=True, default=uuid4)
    
    # ============================================================================
    # Organizational Hierarchy
    # ============================================================================
    project_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('projects.id'), nullable=False, index=True)
    project_code = Column(String(50), nullable=False)
    project_name = Column(String(200))
    
    wave_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('waves.id'), index=True)
    wave_name = Column(String(100))
    wave_sequence = Column(Integer)
    
    operating_company_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('operating_companies.id'), index=True)
    operating_company_code = Column(String(50))
    operating_company_name = Column(String(200))
    
    batch_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('batches.id'), index=True)
    batch_name = Column(String(100))
    
    dataset_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('datasets.id'), index=True)
    dataset_name = Column(String(200))
    
    entity_type_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('entity_types.id'), index=True)
    entity_type_name = Column(String(100))
    
    erp_module_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('erp_modules.id'), index=True)
    erp_module_name = Column(String(255))
    
    # ============================================================================
    # File Identification & Storage
    # ============================================================================
    original_filename = Column(String(255), nullable=False, index=True)
    stored_filename = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    minio_bucket = Column(String(100), nullable=False)
    minio_object_key = Column(Text, nullable=False)
    minio_object_url = Column(Text)
    
    # ============================================================================
    # File Metadata
    # ============================================================================
    file_size_bytes = Column(BigInteger, nullable=False)
    file_size_mb = Column(Numeric(10, 2))
    mime_type = Column(String(100), index=True)
    file_extension = Column(String(10))
    file_encoding = Column(String(50))
    sha256_hash = Column(String(64), nullable=False, index=True)
    md5_hash = Column(String(32))
    
    # ============================================================================
    # File Purpose & Classification
    # ============================================================================
    file_purpose = Column(String(100))
    file_category = Column(String(50))
    file_type = Column(String(50), index=True)
    file_source = Column(String(100))
    file_description = Column(Text)
    file_tags = Column(JSONB)
    
    # ============================================================================
    # Data Profile
    # ============================================================================
    record_count = Column(Integer)
    column_count = Column(Integer)
    has_header = Column(Boolean)
    delimiter = Column(String(5))
    sheet_name = Column(String(100))
    data_profile = Column(JSONB)
    
    # ============================================================================
    # Processing Status & Workflow
    # ============================================================================
    processing_status = Column(String(50), nullable=False, default='uploaded', index=True)
    processing_stage = Column(String(50))
    processing_started_at = Column(TIMESTAMP(timezone=True))
    processing_completed_at = Column(TIMESTAMP(timezone=True))
    processing_duration_seconds = Column(Integer)
    processing_error = Column(Text)
    processing_logs = Column(JSONB)
    
    # ============================================================================
    # Validation & Quality
    # ============================================================================
    is_validated = Column(Boolean, default=False, nullable=False, index=True)
    validation_status = Column(String(50), index=True)
    validation_score = Column(Numeric(5, 2))
    validation_timestamp = Column(TIMESTAMP(timezone=True))
    validated_by = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    validation_rules_applied = Column(JSONB)
    validation_results = Column(JSONB)
    validation_errors = Column(JSONB)
    validation_warnings = Column(JSONB)
    
    # ============================================================================
    # Data Quality Metrics
    # ============================================================================
    completeness_score = Column(Numeric(5, 2))
    accuracy_score = Column(Numeric(5, 2))
    consistency_score = Column(Numeric(5, 2))
    duplicate_count = Column(Integer)
    null_count = Column(Integer)
    error_record_count = Column(Integer)
    
    # ============================================================================
    # Data Cleaning (Rules Engine Integration)
    # ============================================================================
    cleaning_status = Column(String(50), index=True)  # PENDING, RUNNING, COMPLETED, FAILED
    cleaning_execution_id = Column(PostgreSQL_UUID(as_uuid=True))  # Link to rule_executions table
    quality_score = Column(Numeric(5, 2))  # Overall quality score after cleaning (0-100)
    cleaning_started_at = Column(TIMESTAMP(timezone=True))
    cleaning_completed_at = Column(TIMESTAMP(timezone=True))
    cleaning_duration_seconds = Column(Integer)
    cleaning_records_processed = Column(Integer)
    cleaning_records_modified = Column(Integer)
    cleaning_error_message = Column(Text)
    
    # ============================================================================
    # OSM Address Validation & Enrichment (2026-01-21)
    # Columns exist in database - added to model for ORM access
    # ============================================================================
    osm_validation_status = Column(String(50), index=True)  # queued, processing, completed, failed
    osm_validation_execution_id = Column(String(255))  # Celery task ID
    osm_validation_started_at = Column(TIMESTAMP(timezone=True))
    osm_validation_completed_at = Column(TIMESTAMP(timezone=True))
    osm_validation_duration_seconds = Column(Integer)
    osm_validated_at = Column(TIMESTAMP(timezone=True))
    osm_addresses_validated = Column(Integer)
    osm_addresses_enriched = Column(Integer)
    osm_enriched_file_path = Column(Text)
    osm_enrichment_summary = Column(JSONB)
    osm_validation_error_message = Column(Text)

    # ============================================================================
    # Qualification Scoring (Data Profiling & Readiness)
    # ============================================================================
    qualification_status = Column(String(30), index=True)       # pending/running/completed/failed
    qualification_score = Column(Numeric(7, 4))                 # readiness score 0-100
    qualification_decision = Column(String(30), index=True)     # BLOCKED/READY_FOR_LOAD/READY_WITH_FIXES
    qualification_completed_at = Column(TIMESTAMP(timezone=True))

    # ============================================================================
    # File Promotion (Source Table Generation)
    # ============================================================================
    promotion_status = Column(String(30))  # pending/in_progress/completed/failed
    promotion_source_table_name = Column(String(200))
    promoted_at = Column(TIMESTAMP(timezone=True))

    # ============================================================================
    # Upload & User Context
    # ============================================================================
    uploaded_by = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'), nullable=False, index=True)
    uploaded_by_username = Column(String(100))
    uploaded_by_email = Column(String(255))
    upload_timestamp = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, index=True)
    upload_ip_address = Column(String(45))
    upload_user_agent = Column(Text)
    upload_session_id = Column(String(100))
    
    # ============================================================================
    # Access & Security
    # ============================================================================
    is_confidential = Column(Boolean, default=False)
    is_pii = Column(Boolean, default=False)
    is_encrypted = Column(Boolean, default=False)
    encryption_algorithm = Column(String(50))
    access_level = Column(String(50))
    retention_days = Column(Integer)
    expiry_date = Column(TIMESTAMP(timezone=True))
    
    # ============================================================================
    # Lineage & Relationships
    # ============================================================================
    parent_file_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('file_catalog.file_id'))  # ← FIXED: was 'files.file_id'
    version_number = Column(Integer, default=1, index=True)
    is_latest_version = Column(Boolean, default=True, index=True)
    replaced_by_file_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('file_catalog.file_id'))  # ← FIXED: was 'files.file_id'
    source_file_ids = Column(ARRAY(PostgreSQL_UUID))
    lineage_path = Column(Text)
    
    # ============================================================================
    # Business Context
    # ============================================================================
    business_owner = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    business_owner_name = Column(String(200))
    technical_owner = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    technical_owner_name = Column(String(200))
    data_steward = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    data_steward_name = Column(String(200))
    
    # ============================================================================
    # Oracle Fusion Context
    # ============================================================================
    target_erp_system_id = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('erp_systems.id'))
    target_erp_name = Column(String(100))
    target_module = Column(String(100))
    target_object = Column(String(100))
    load_method = Column(String(50))
    load_template = Column(String(200))
    
    # ============================================================================
    # Statistics & Metrics
    # ============================================================================
    download_count = Column(Integer, default=0)
    last_downloaded_at = Column(TIMESTAMP(timezone=True))
    last_downloaded_by = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    view_count = Column(Integer, default=0)
    last_viewed_at = Column(TIMESTAMP(timezone=True))
    
    # ============================================================================
    # Custom Attributes
    # ============================================================================
    custom_attributes = Column(JSONB)
    metadata_ = Column("metadata", JSONB)
    
    # ============================================================================
    # Audit Trail
    # ============================================================================
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, default=datetime.utcnow, index=True)
    created_by = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    updated_at = Column(TIMESTAMP(timezone=True), onupdate=datetime.utcnow)
    updated_by = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    
    # ============================================================================
    # Soft Delete
    # ============================================================================
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    deleted_at = Column(TIMESTAMP(timezone=True))
    deleted_by = Column(PostgreSQL_UUID(as_uuid=True), ForeignKey('users.id'))
    deletion_reason = Column(Text)
    
    # ============================================================================
    # Relationships
    # ============================================================================
    project = relationship("Project", back_populates="files")
    wave = relationship("Wave", back_populates="files")
    operating_company = relationship("OperatingCompany", back_populates="files")
    batch = relationship("Batch", back_populates="catalog_files")
    dataset = relationship("Dataset", back_populates="files")
    entity_type = relationship("EntityType", back_populates="files")
    
    uploader = relationship("User", back_populates="uploaded_files", foreign_keys=[uploaded_by])
    validator = relationship("User", back_populates="validated_files", foreign_keys=[validated_by])
    creator = relationship("User", back_populates="created_files", foreign_keys=[created_by])
    
    parent_file = relationship("FileCatalog", foreign_keys=[parent_file_id], remote_side=[file_id], backref="child_files")
    replaced_by_file = relationship("FileCatalog", foreign_keys=[replaced_by_file_id], remote_side=[file_id])
    
    erp_system = relationship("ERPSystem", back_populates="files")
    erp_module = relationship("ERPModule", back_populates="files")
    
    
    def __repr__(self):
        return f"<FileCatalog(id={self.file_id}, name={self.original_filename}, project={self.project_code})>"
    
    @property
    def is_data_file(self) -> bool:
        """Check if this is a data file (CSV, Excel, etc.)"""
        data_extensions = ['.csv', '.xlsx', '.xls', '.json', '.xml', '.tsv']
        return self.file_extension.lower() in data_extensions if self.file_extension else False
    
    @property
    def is_document(self) -> bool:
        """Check if this is a document file (PDF, Word, etc.)"""
        doc_extensions = ['.pdf', '.doc', '.docx', '.txt']
        return self.file_extension.lower() in doc_extensions if self.file_extension else False
    
    @property
    def is_image(self) -> bool:
        """Check if this is an image file"""
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg']
        return self.file_extension.lower() in image_extensions if self.file_extension else False
    
    @property
    def file_size_formatted(self) -> str:
        """Get human-readable file size"""
        if not self.file_size_bytes:
            return "0 B"
        
        size = self.file_size_bytes
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
    
    @property
    def processing_duration_formatted(self) -> Optional[str]:
        """Get human-readable processing duration"""
        if not self.processing_duration_seconds:
            return None
        
        seconds = self.processing_duration_seconds
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            minutes = seconds // 60
            secs = seconds % 60
            return f"{minutes}m {secs}s"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}h {minutes}m"
    
    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """
        Convert model to dictionary.
        
        Args:
            include_sensitive: Include sensitive data like IP addresses
        """
        data = {
            'file_id': str(self.file_id),
            'original_filename': self.original_filename,
            'stored_filename': self.stored_filename,
            'file_path': self.file_path,
            
            # File metadata
            'file_size_bytes': self.file_size_bytes,
            'file_size_mb': float(self.file_size_mb) if self.file_size_mb else None,
            'mime_type': self.mime_type,
            'file_extension': self.file_extension,
            'sha256_hash': self.sha256_hash,
            
            # Classification
            'file_purpose': self.file_purpose,
            'file_category': self.file_category,
            'file_type': self.file_type,
            'file_description': self.file_description,
            'file_tags': self.file_tags,
            
            # Organizational context
            'project_id': str(self.project_id),
            'project_code': self.project_code,
            'project_name': self.project_name,
            'wave_id': str(self.wave_id) if self.wave_id else None,
            'batch_id': str(self.batch_id) if self.batch_id else None,
            'dataset_id': str(self.dataset_id) if self.dataset_id else None,
            'erp_module_id': str(self.erp_module_id) if self.erp_module_id else None,
            'erp_module_name': self.erp_module_name,
                        
            # Processing
            'processing_status': self.processing_status,
            'processing_stage': self.processing_stage,
            'record_count': self.record_count,
            
            # Validation
            'is_validated': self.is_validated,
            'validation_status': self.validation_status,
            'validation_score': float(self.validation_score) if self.validation_score else None,
            
            # Data Cleaning
            'cleaning_status': self.cleaning_status,
            'cleaning_execution_id': str(self.cleaning_execution_id) if self.cleaning_execution_id else None,
            'quality_score': float(self.quality_score) if self.quality_score else None,
            'cleaning_records_processed': self.cleaning_records_processed,
            'cleaning_records_modified': self.cleaning_records_modified,
            
            # OSM Address Validation
            'osm_validation_status': self.osm_validation_status,
            'osm_validation_execution_id': self.osm_validation_execution_id,
            'osm_addresses_validated': self.osm_addresses_validated,
            'osm_addresses_enriched': self.osm_addresses_enriched,
            'osm_enriched_file_path': self.osm_enriched_file_path,
            
            # Timestamps
            'upload_timestamp': self.upload_timestamp.isoformat() if self.upload_timestamp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_sensitive:
            data['upload_ip_address'] = self.upload_ip_address
            data['upload_user_agent'] = self.upload_user_agent
            data['uploaded_by_email'] = self.uploaded_by_email
        
        return data
