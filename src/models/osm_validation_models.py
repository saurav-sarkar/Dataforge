"""
DataForge AI - OSM Validation Results Model
SQLAlchemy model for osm_validation_results table

Location: src/models/osm_validation_models.py

🔧 FIX (2026-01-20): Corrected to match actual database schema (70 columns)

CHANGES FROM ORIGINAL:
- Primary key: execution_id (String) → id (UUID) with separate execution_id column
- status → execution_status
- addresses_processed → total_addresses (addresses_processed doesn't exist in DB)
- api_calls_made → api_calls_total
- average_api_time_ms → api_average_response_time_ms
- Removed columns that don't exist in DB
- Added columns that exist in DB but were missing from model
"""

from sqlalchemy import Column, String, Integer, Boolean, Text, Numeric, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP
from datetime import datetime
from typing import Optional, Dict, Any
import uuid

from src.models.base import Base


class OSMValidationResults(Base):
    """
    OSM validation results table - tracks address validation and geocoding results.
    
    🔧 CORRECTED: Now matches actual database schema with 70 columns.
    
    Stores comprehensive metrics for each OSM validation execution including:
    - Address processing statistics
    - Geocoding confidence and success rates
    - API performance metrics (timing, caching, rate limiting)
    - Per-address timing data
    - File paths and versions
    """
    
    __tablename__ = "osm_validation_results"
    __table_args__ = (
        Index('idx_osm_validation_results_file_id', 'file_id'),
        Index('idx_osm_validation_results_execution_status', 'execution_status'),
        {'schema': 'public'}
    )
    
    # ═══════════════════════════════════════════════════════════════════════════
    # PRIMARY KEY & REFERENCES - 🔧 CORRECTED: id is UUID, not execution_id
    # ═══════════════════════════════════════════════════════════════════════════
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, 
                server_default="gen_random_uuid()", comment="Primary key UUID")
    file_id = Column(UUID(as_uuid=True), nullable=False, index=True, 
                     comment="File UUID from file_catalog")
    execution_id = Column(UUID(as_uuid=True), comment="Celery task ID (UUID, not String)")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # TIMESTAMPS
    # ═══════════════════════════════════════════════════════════════════════════
    execution_timestamp = Column(TIMESTAMP(timezone=True), nullable=False, 
                                 server_default="now()", comment="When execution was created")
    execution_started_at = Column(TIMESTAMP(timezone=True), comment="Validation start timestamp")
    execution_completed_at = Column(TIMESTAMP(timezone=True), comment="Validation completion timestamp")
    estimated_completion_time = Column(TIMESTAMP(timezone=True), comment="ETA for completion")
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default="now()")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CONFIGURATION
    # ═══════════════════════════════════════════════════════════════════════════
    validation_type = Column(String, server_default="'osm_nominatim'", 
                            comment="Type of validation (osm_nominatim, google, etc.)")
    validation_provider = Column(String, comment="Provider name")
    country_filter = Column(String, comment="Country filter applied (US, CA, GB, etc.)")
    configuration = Column(JSONB, comment="Full configuration as JSON")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # ADDRESS COUNTS - 🔧 CORRECTED: Use total_addresses, not addresses_processed
    # ═══════════════════════════════════════════════════════════════════════════
    total_addresses = Column(Integer, comment="Total addresses in file")
    addresses_filtered = Column(Integer, comment="Addresses filtered out (wrong country, etc.)")
    addresses_to_validate = Column(Integer, comment="Addresses to be validated after filtering")
    addresses_validated = Column(Integer, comment="Addresses successfully validated")
    addresses_enriched = Column(Integer, comment="Addresses enriched with coordinates")
    addresses_failed = Column(Integer, comment="Addresses that failed validation")
    addresses_skipped = Column(Integer, comment="Addresses skipped (invalid format)")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # VALIDATION RESULTS (JSONB)
    # ═══════════════════════════════════════════════════════════════════════════
    validation_by_status = Column(JSONB, comment="Counts by validation status")
    validation_by_country = Column(JSONB, comment="Counts by country")
    enrichment_fields_added = Column(JSONB, comment="Fields that were enriched")
    enrichment_summary = Column(JSONB, comment="Summary of enrichment results")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CONFIDENCE METRICS - 🔧 CORRECTED: Use Numeric, not Float
    # ═══════════════════════════════════════════════════════════════════════════
    confidence_distribution = Column(JSONB, comment="Distribution: {low: count, medium: count, high: count}")
    average_confidence = Column(Numeric, comment="Average confidence score (0-1)")
    median_confidence = Column(Numeric, comment="Median confidence score")
    min_confidence = Column(Numeric, comment="Minimum confidence score")
    max_confidence = Column(Numeric, comment="Maximum confidence score")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # API METRICS - 🔧 CORRECTED COLUMN NAMES
    # ═══════════════════════════════════════════════════════════════════════════
    api_calls_total = Column(Integer, comment="Total API calls to OSM")  # Was: api_calls_made
    api_calls_successful = Column(Integer, comment="Successful API calls")
    api_calls_failed = Column(Integer, comment="Failed API calls")
    api_calls_retried = Column(Integer, comment="Retried API calls")
    api_rate_limited = Column(Integer, comment="Rate-limited API calls")
    api_average_response_time_ms = Column(Integer, comment="Average API response time (ms)")  # Was: average_api_time_ms
    api_timing_statistics = Column(JSONB, comment="Detailed timing stats: {p50, p95, p99, etc.}")
    api_quota_used = Column(Integer, comment="API quota consumed")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # TIMING (JSONB)
    # ═══════════════════════════════════════════════════════════════════════════
    timing_by_result_type = Column(JSONB, comment="Timing stats by result type")
    per_address_timing = Column(JSONB, comment="Per-address timing data")
    timing_breakdown = Column(JSONB, comment="Breakdown of time spent in each phase")
    slowest_addresses = Column(JSONB, comment="Top N slowest addresses")
    fastest_batches = Column(JSONB, comment="Top N fastest batches")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # EXECUTION TIMING
    # ═══════════════════════════════════════════════════════════════════════════
    execution_duration_ms = Column(Integer, comment="Total execution time in milliseconds")
    processing_rate_addresses_per_sec = Column(Numeric, comment="Processing rate")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # CACHE
    # ═══════════════════════════════════════════════════════════════════════════
    cache_hits = Column(Integer, comment="Requests served from cache")
    cache_misses = Column(Integer, comment="Requests requiring API calls")
    cache_hit_rate = Column(Numeric, comment="Cache hit rate (0-1)")
    cache_performance = Column(JSONB, comment="Detailed cache metrics")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # GEOGRAPHIC
    # ═══════════════════════════════════════════════════════════════════════════
    countries_covered = Column(JSONB, comment="List of countries in data")
    us_states_covered = Column(JSONB, comment="List of US states in data")
    coordinate_bounds = Column(JSONB, comment="Bounding box of coordinates")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # STATUS & ERRORS - 🔧 CORRECTED: execution_status, not status
    # ═══════════════════════════════════════════════════════════════════════════
    execution_status = Column(String, nullable=False, server_default="'queued'", index=True,
                             comment="Status: queued, processing, completed, failed")
    error_message = Column(Text, comment="Error message if failed")
    error_details = Column(JSONB, comment="Detailed error information")
    errors_by_type = Column(JSONB, comment="Count of errors by type")
    error_timing_impact = Column(JSONB, comment="How errors affected timing")
    warnings = Column(JSONB, comment="Non-fatal warnings")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # QUALITY METRICS
    # ═══════════════════════════════════════════════════════════════════════════
    quality_before = Column(JSONB, comment="Data quality metrics before validation")
    quality_after = Column(JSONB, comment="Data quality metrics after validation")
    quality_improvement = Column(JSONB, comment="Quality improvement summary")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # EXECUTION CONTEXT
    # ═══════════════════════════════════════════════════════════════════════════
    executed_by = Column(UUID(as_uuid=True), comment="User who triggered validation")
    execution_mode = Column(String, comment="sync, async, batch")
    created_by = Column(UUID(as_uuid=True), comment="User who created the record")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # COST TRACKING
    # ═══════════════════════════════════════════════════════════════════════════
    estimated_cost = Column(Numeric, comment="Estimated cost of validation")
    cost_currency = Column(String, comment="Currency (USD, EUR, etc.)")
    cost_breakdown = Column(JSONB, comment="Cost breakdown by component")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # METADATA - 🔧 FIX: 'metadata' is reserved in SQLAlchemy, use 'metadata_'
    # ═══════════════════════════════════════════════════════════════════════════
    metadata_ = Column("metadata", JSONB, comment="Additional metadata")
    validator_version = Column(String, comment="Version of validator used")
    osm_data_version = Column(String, comment="Version of OSM data used")
    
    # ═══════════════════════════════════════════════════════════════════════════
    # REPORT
    # ═══════════════════════════════════════════════════════════════════════════
    report_generated = Column(Boolean, server_default="false", comment="Whether report was generated")
    report_path = Column(Text, comment="Path to generated report")
    
    def __repr__(self):
        return f"<OSMValidationResults(id={self.id}, file_id={self.file_id}, status={self.execution_status})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for API responses."""
        return {
            # IDs
            'id': str(self.id) if self.id else None,
            'execution_id': str(self.execution_id) if self.execution_id else None,
            'file_id': str(self.file_id) if self.file_id else None,
            
            # Status - 🔧 CORRECTED
            'execution_status': self.execution_status,
            
            # Address counts - 🔧 CORRECTED: use total_addresses
            'total_addresses': self.total_addresses,
            'addresses_to_validate': self.addresses_to_validate,
            'addresses_validated': self.addresses_validated,
            'addresses_enriched': self.addresses_enriched,
            'addresses_failed': self.addresses_failed,
            'addresses_skipped': self.addresses_skipped,
            
            # Confidence
            'average_confidence': float(self.average_confidence) if self.average_confidence else None,
            'median_confidence': float(self.median_confidence) if self.median_confidence else None,
            'confidence_distribution': self.confidence_distribution,
            
            # API metrics - 🔧 CORRECTED
            'api_calls_total': self.api_calls_total,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'cache_hit_rate': float(self.cache_hit_rate) if self.cache_hit_rate else None,
            'api_average_response_time_ms': self.api_average_response_time_ms,
            'api_timing_statistics': self.api_timing_statistics,
            
            # Timing
            'timing_by_result_type': self.timing_by_result_type,
            'per_address_timing': self.per_address_timing,
            'slowest_addresses': self.slowest_addresses,
            'cache_performance': self.cache_performance,
            'execution_duration_ms': self.execution_duration_ms,
            
            # Timestamps
            'execution_timestamp': self.execution_timestamp.isoformat() if self.execution_timestamp else None,
            'execution_started_at': self.execution_started_at.isoformat() if self.execution_started_at else None,
            'execution_completed_at': self.execution_completed_at.isoformat() if self.execution_completed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            
            # Configuration
            'validation_type': self.validation_type,
            'country_filter': self.country_filter,
            'configuration': self.configuration,
            
            # Quality
            'quality_before': self.quality_before,
            'quality_after': self.quality_after,
            'quality_improvement': self.quality_improvement,
            
            # Errors
            'error_message': self.error_message,
            'error_details': self.error_details,
            'warnings': self.warnings,
            
            # Report
            'report_generated': self.report_generated,
            'report_path': self.report_path,
        }
    
    # ═══════════════════════════════════════════════════════════════════════════
    # COMPATIBILITY PROPERTIES - Allow old code to work with new column names
    # ═══════════════════════════════════════════════════════════════════════════
    @property
    def status(self) -> str:
        """Backwards compatibility: status → execution_status"""
        return self.execution_status
    
    @status.setter
    def status(self, value: str):
        """Backwards compatibility: status → execution_status"""
        self.execution_status = value
    
    @property
    def addresses_processed(self) -> int:
        """Backwards compatibility: addresses_processed → total_addresses"""
        return self.total_addresses
    
    @addresses_processed.setter
    def addresses_processed(self, value: int):
        """Backwards compatibility: addresses_processed → total_addresses"""
        self.total_addresses = value
    
    @property
    def api_calls_made(self) -> int:
        """Backwards compatibility: api_calls_made → api_calls_total"""
        return self.api_calls_total
    
    @api_calls_made.setter
    def api_calls_made(self, value: int):
        """Backwards compatibility: api_calls_made → api_calls_total"""
        self.api_calls_total = value


__all__ = ['OSMValidationResults']
