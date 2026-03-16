"""
DataForge AI - Transformation Results Model
SQLAlchemy model for transformation_results table

Location: src/models/transformation_models.py
"""
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from typing import Optional, Dict, Any
import uuid

from src.models.base import Base

class TransformationResults(Base):
    """
    Transformation results table - tracks Rules Engine execution results.
    
    Stores comprehensive metrics for each transformation execution including:
    - Processing statistics (records, rules, quality)
    - Timing data (total, per-rule, slowest/fastest)
    - File paths and versions
    - Error tracking and status
    """
    
    __tablename__ = "transformation_results"
    __table_args__ = {'schema': 'public'}
    
    # Primary Key
    execution_id = Column(String(100), primary_key=True, comment="Celery task ID")
    
    # File Reference
    file_id = Column(UUID(as_uuid=True), nullable=False, index=True, comment="File UUID from file_catalog")
    
    # Status
    status = Column(String(50), nullable=False, index=True, comment="completed, failed, processing")
    
    # Processing Statistics
    records_processed = Column(Integer, comment="Total records in file")
    records_modified = Column(Integer, comment="Records changed by transformations")
    rules_applied = Column(Integer, comment="Number of rules executed")
    rules_successful = Column(Integer, comment="Rules that completed successfully")
    rules_failed = Column(Integer, comment="Rules that failed")
    rules_skipped = Column(Integer, comment="Rules skipped (conditions not met)")
    
    # Quality Metrics
    quality_score_before = Column(Float, comment="Quality score before transformation (0-100)")
    quality_score_after = Column(Float, comment="Quality score after transformation (0-100)")
    quality_improvement = Column(Float, comment="Percentage point improvement")
    quality_improvement_percent = Column(Float, comment="Relative percentage improvement")
    
    # Timing Data (Total)
    duration_seconds = Column(Float, comment="Total execution time in seconds")
    started_at = Column(DateTime, index=True, comment="Transformation start timestamp")
    completed_at = Column(DateTime, index=True, comment="Transformation completion timestamp")
    
    # Timing Data (Granular) - JSONB for flexibility
    rules_timing_details = Column(JSONB, comment="Per-rule timing: {rule_id: {duration_ms, records_affected}}")
    slowest_rules = Column(JSONB, comment="Top 10 slowest rules with timings")
    fastest_rules = Column(JSONB, comment="Top 10 fastest rules with timings")
    most_effective_rules = Column(JSONB, comment="Top 10 rules by records affected")
    
    # Timing Breakdowns
    load_time_seconds = Column(Float, comment="Time to load file from MinIO")
    transform_time_seconds = Column(Float, comment="Time for actual transformations")
    save_time_seconds = Column(Float, comment="Time to save transformed file")
    quality_calc_time_seconds = Column(Float, comment="Time for quality score calculation")
    
    # File Paths
    source_file_path = Column(Text, comment="Path to source file in MinIO")
    transformed_file_path = Column(Text, comment="Path to transformed file in MinIO")
    
    # Configuration
    entity_types_processed = Column(JSONB, comment="List of entity types processed (ADDRESS, CUSTOMER, etc.)")
    ruleset_version = Column(String(50), comment="Version of ruleset used")
    source_file_stage = Column(String(50), comment="Source stage: raw, cleaned")
    
    # Error Tracking
    error_message = Column(Text, comment="Error message if status=failed")
    error_type = Column(String(100), comment="Error type/class name")
    error_stacktrace = Column(Text, comment="Full error stacktrace")
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="Record creation timestamp")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="Last update timestamp")
    
    # Additional Context
    execution_metadata = Column(JSONB, comment="Additional execution context (env, worker, etc.)")
    
    def __repr__(self):
        return f"<TransformationResults(execution_id={self.execution_id}, file_id={self.file_id}, status={self.status})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for API responses."""
        return {
            'execution_id': self.execution_id,
            'file_id': str(self.file_id) if self.file_id else None,
            'status': self.status,
            'records_processed': self.records_processed,
            'records_modified': self.records_modified,
            'rules_applied': self.rules_applied,
            'rules_successful': self.rules_successful,
            'rules_failed': self.rules_failed,
            'rules_skipped': self.rules_skipped,
            'quality_score_before': self.quality_score_before,
            'quality_score_after': self.quality_score_after,
            'quality_improvement': self.quality_improvement,
            'quality_improvement_percent': self.quality_improvement_percent,
            'duration_seconds': self.duration_seconds,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'rules_timing_details': self.rules_timing_details,
            'slowest_rules': self.slowest_rules,
            'fastest_rules': self.fastest_rules,
            'most_effective_rules': self.most_effective_rules,
            'load_time_seconds': self.load_time_seconds,
            'transform_time_seconds': self.transform_time_seconds,
            'save_time_seconds': self.save_time_seconds,
            'quality_calc_time_seconds': self.quality_calc_time_seconds,
            'source_file_path': self.source_file_path,
            'transformed_file_path': self.transformed_file_path,
            'entity_types_processed': self.entity_types_processed,
            'ruleset_version': self.ruleset_version,
            'source_file_stage': self.source_file_stage,
            'error_message': self.error_message,
            'error_type': self.error_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'execution_metadata': self.execution_metadata,
        }


__all__ = ['TransformationResults']
