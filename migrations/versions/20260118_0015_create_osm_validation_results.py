"""Create osm_validation_results table with per-address timing tracking

Revision ID: 20260118_0015_create_osm_validation_results
Revises: 20260118_0014_create_transformation_results
Create Date: 2026-01-18 10:35:00

ENHANCED VERSION - Includes per-address validation timing and detailed API performance metrics
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, TIMESTAMP

# revision identifiers, used by Alembic.
revision = '20260118_0015_create_osm_validation_results'
down_revision = '20260118_0014_create_transformation_results'
branch_labels = None
depends_on = None


def upgrade():
    """Create osm_validation_results table with comprehensive timing tracking"""
    
    op.create_table(
        'osm_validation_results',
        
        # Primary identification
        sa.Column('id', UUID(as_uuid=True), 
                  primary_key=True, 
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Unique identifier for OSM validation result record'),
        
        # Foreign key to file_catalog
        sa.Column('file_id', UUID(as_uuid=True), 
                  sa.ForeignKey('file_catalog.file_id', ondelete='CASCADE'),
                  nullable=False,
                  index=True,
                  comment='Reference to file in file_catalog'),
        
        # Execution tracking
        sa.Column('execution_id', UUID(as_uuid=True),
                  nullable=True,
                  index=True,
                  comment='Celery task execution ID for tracking async operations'),
        
        sa.Column('execution_timestamp', TIMESTAMP(timezone=True),
                  server_default=sa.func.now(),
                  nullable=False,
                  index=True,
                  comment='When this OSM validation was executed'),
        
        # Validation type and configuration
        sa.Column('validation_type', sa.VARCHAR(100),
                  nullable=False,
                  server_default='osm_nominatim',
                  comment='Type of validation: osm_nominatim, google_geocoding, here_geocoding, etc.'),
        
        sa.Column('validation_provider', sa.VARCHAR(100),
                  nullable=True,
                  comment='Specific provider used: nominatim, photon, pelias, etc.'),
        
        sa.Column('country_filter', sa.VARCHAR(10),
                  nullable=True,
                  index=True,
                  comment='Country code filter applied (US, CA, GB, etc.)'),
        
        sa.Column('configuration', JSONB,
                  nullable=True,
                  comment='''Complete validation configuration:
                  {
                    "country_filter": "US",
                    "confidence_threshold": 0.8,
                    "max_retries": 3,
                    "timeout_seconds": 30,
                    "batch_size": 100
                  }'''),
        
        # Address processing statistics
        sa.Column('total_addresses', sa.INTEGER,
                  nullable=True,
                  comment='Total number of addresses in file'),
        
        sa.Column('addresses_filtered', sa.INTEGER,
                  nullable=True,
                  comment='Addresses excluded by country filter'),
        
        sa.Column('addresses_to_validate', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses selected for validation'),
        
        sa.Column('addresses_validated', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses successfully validated'),
        
        sa.Column('addresses_enriched', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses enriched with coordinates'),
        
        sa.Column('addresses_failed', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses that failed validation'),
        
        sa.Column('addresses_skipped', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses skipped (invalid, empty, etc.)'),
        
        # Validation results breakdown
        sa.Column('validation_by_status', JSONB,
                  nullable=True,
                  comment='''Breakdown of validation results:
                  {
                    "exact_match": 5200,
                    "partial_match": 2100,
                    "no_match": 800,
                    "invalid_address": 400,
                    "ambiguous": 200
                  }'''),
        
        sa.Column('validation_by_country', JSONB,
                  nullable=True,
                  comment='''Results grouped by country:
                  {
                    "US": {"validated": 8000, "enriched": 7500},
                    "CA": {"validated": 500, "enriched": 450}
                  }'''),
        
        # Enrichment details
        sa.Column('enrichment_fields_added', JSONB,
                  nullable=True,
                  comment='''List of fields added during enrichment:
                  ["latitude", "longitude", "osm_id", "place_type", "osm_confidence", "formatted_address"]'''),
        
        sa.Column('enrichment_summary', JSONB,
                  nullable=True,
                  comment='''Detailed enrichment statistics:
                  {
                    "coordinates_added": 7500,
                    "osm_ids_added": 7500,
                    "place_types_added": 7500,
                    "formatted_addresses_added": 7200,
                    "average_confidence": 0.87
                  }'''),
        
        # Confidence scoring
        sa.Column('confidence_distribution', JSONB,
                  nullable=True,
                  comment='''Distribution of confidence scores:
                  {
                    "0.9-1.0": 4500,
                    "0.8-0.9": 2000,
                    "0.7-0.8": 800,
                    "0.6-0.7": 200,
                    "<0.6": 0
                  }'''),
        
        sa.Column('average_confidence', sa.NUMERIC(5, 4),
                  nullable=True,
                  comment='Average confidence score across all validated addresses'),
        
        sa.Column('median_confidence', sa.NUMERIC(5, 4),
                  nullable=True,
                  comment='Median confidence score'),
        
        sa.Column('min_confidence', sa.NUMERIC(5, 4),
                  nullable=True,
                  comment='Minimum confidence score'),
        
        sa.Column('max_confidence', sa.NUMERIC(5, 4),
                  nullable=True,
                  comment='Maximum confidence score'),
        
        # OSM API performance metrics
        sa.Column('api_calls_total', sa.INTEGER,
                  nullable=True,
                  comment='Total number of API calls made to OSM/Nominatim'),
        
        sa.Column('api_calls_successful', sa.INTEGER,
                  nullable=True,
                  comment='Number of successful API calls'),
        
        sa.Column('api_calls_failed', sa.INTEGER,
                  nullable=True,
                  comment='Number of failed API calls'),
        
        sa.Column('api_calls_retried', sa.INTEGER,
                  nullable=True,
                  comment='Number of API calls that required retry'),
        
        sa.Column('api_rate_limited', sa.INTEGER,
                  nullable=True,
                  comment='Number of times rate limiting was encountered'),
        
        sa.Column('api_average_response_time_ms', sa.INTEGER,
                  nullable=True,
                  comment='Average API response time in milliseconds'),
        
        # ⭐ NEW: Detailed API timing statistics
        sa.Column('api_timing_statistics', JSONB,
                  nullable=True,
                  comment='''Detailed API call timing statistics:
                  {
                    "average_ms": 245,
                    "median_ms": 180,
                    "min_ms": 45,
                    "max_ms": 3500,
                    "p50_ms": 180,
                    "p75_ms": 320,
                    "p90_ms": 480,
                    "p95_ms": 650,
                    "p99_ms": 1200,
                    "standard_deviation_ms": 125
                  }'''),
        
        # ⭐ NEW: Per-validation-result timing
        sa.Column('timing_by_result_type', JSONB,
                  nullable=True,
                  comment='''Average timing breakdown by validation result:
                  {
                    "exact_match": {
                      "count": 5200,
                      "avg_api_time_ms": 180,
                      "avg_total_time_ms": 195,
                      "total_time_seconds": 1014
                    },
                    "partial_match": {
                      "count": 2100,
                      "avg_api_time_ms": 420,
                      "avg_total_time_ms": 445,
                      "total_time_seconds": 934.5
                    },
                    "no_match": {
                      "count": 800,
                      "avg_api_time_ms": 850,
                      "avg_total_time_ms": 880,
                      "total_time_seconds": 704
                    }
                  }'''),
        
        # ⭐ NEW: Per-address processing breakdown
        sa.Column('per_address_timing', JSONB,
                  nullable=True,
                  comment='''Average time breakdown per address:
                  {
                    "address_parsing_ms": 12,
                    "cache_lookup_ms": 3,
                    "api_call_ms": 245,
                    "response_parsing_ms": 18,
                    "data_enrichment_ms": 8,
                    "database_update_ms": 5,
                    "total_per_address_ms": 291
                  }'''),
        
        # ⭐ NEW: Timing breakdown by phase
        sa.Column('timing_breakdown', JSONB,
                  nullable=True,
                  comment='''Time breakdown by processing phase:
                  {
                    "file_load_ms": 650,
                    "address_extraction_ms": 380,
                    "filtering_ms": 120,
                    "cache_operations_ms": 890,
                    "api_calls_total_ms": 58750,
                    "data_enrichment_ms": 1200,
                    "file_save_ms": 780,
                    "database_update_ms": 95,
                    "total_ms": 62865
                  }'''),
        
        # ⭐ NEW: Slowest addresses for debugging
        sa.Column('slowest_addresses', JSONB,
                  nullable=True,
                  comment='''Top 10 slowest addresses to validate (for debugging):
                  [
                    {
                      "row_number": 1547,
                      "address_snippet": "123 Main St...",
                      "validation_time_ms": 3500,
                      "api_calls_made": 3,
                      "result": "partial_match",
                      "reason_for_slowness": "multiple_retries"
                    }
                  ]'''),
        
        # ⭐ NEW: Fastest validation batches
        sa.Column('fastest_batches', JSONB,
                  nullable=True,
                  comment='''Fastest processing batches (for optimization):
                  [
                    {
                      "batch_number": 3,
                      "addresses_count": 100,
                      "total_time_ms": 8500,
                      "avg_time_per_address_ms": 85,
                      "cache_hit_rate": 0.85
                    }
                  ]'''),
        
        sa.Column('api_quota_used', sa.INTEGER,
                  nullable=True,
                  comment='API quota consumed during this validation'),
        
        # Cache performance
        sa.Column('cache_hits', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses resolved from cache'),
        
        sa.Column('cache_misses', sa.INTEGER,
                  nullable=True,
                  comment='Number of addresses requiring new API call'),
        
        sa.Column('cache_hit_rate', sa.NUMERIC(5, 4),
                  nullable=True,
                  comment='Cache hit rate percentage (0.0 to 1.0)'),
        
        # ⭐ NEW: Cache timing impact
        sa.Column('cache_performance', JSONB,
                  nullable=True,
                  comment='''Cache performance metrics:
                  {
                    "cache_hit_avg_time_ms": 3,
                    "cache_miss_avg_time_ms": 245,
                    "time_saved_by_cache_seconds": 1815,
                    "cache_efficiency": 0.988
                  }'''),
        
        # Geographic coverage
        sa.Column('countries_covered', JSONB,
                  nullable=True,
                  comment='Array of country codes covered: ["US", "CA", "GB"]'),
        
        sa.Column('us_states_covered', JSONB,
                  nullable=True,
                  comment='Array of US state codes: ["CA", "NY", "TX"]'),
        
        sa.Column('coordinate_bounds', JSONB,
                  nullable=True,
                  comment='''Geographic bounding box of all validated addresses:
                  {
                    "min_lat": 25.5,
                    "max_lat": 49.0,
                    "min_lon": -125.0,
                    "max_lon": -66.0
                  }'''),
        
        # Performance metrics
        sa.Column('execution_started_at', TIMESTAMP(timezone=True),
                  nullable=True,
                  comment='When validation execution started'),
        
        sa.Column('execution_completed_at', TIMESTAMP(timezone=True),
                  nullable=True,
                  comment='When validation execution completed'),
        
        sa.Column('execution_duration_ms', sa.INTEGER,
                  nullable=True,
                  comment='Total execution time in milliseconds'),
        
        sa.Column('processing_rate_addresses_per_sec', sa.NUMERIC(10, 2),
                  nullable=True,
                  comment='Processing throughput (addresses/second)'),
        
        sa.Column('estimated_completion_time', TIMESTAMP(timezone=True),
                  nullable=True,
                  comment='Estimated completion time (for progress tracking)'),
        
        # Error tracking
        sa.Column('execution_status', sa.VARCHAR(50),
                  nullable=False,
                  server_default='queued',
                  index=True,
                  comment='Status: queued, running, completed, failed, cancelled, rate_limited'),
        
        sa.Column('error_message', sa.TEXT,
                  nullable=True,
                  comment='Error message if validation failed'),
        
        sa.Column('error_details', JSONB,
                  nullable=True,
                  comment='Detailed error information including stack trace'),
        
        sa.Column('errors_by_type', JSONB,
                  nullable=True,
                  comment='''Breakdown of errors by type:
                  {
                    "timeout": 15,
                    "invalid_response": 8,
                    "network_error": 3,
                    "rate_limit": 2
                  }'''),
        
        # ⭐ NEW: Error timing impact
        sa.Column('error_timing_impact', JSONB,
                  nullable=True,
                  comment='''Time wasted due to errors:
                  {
                    "timeout_total_time_ms": 45000,
                    "retry_overhead_ms": 12000,
                    "error_handling_overhead_ms": 850,
                    "total_time_lost_ms": 57850
                  }'''),
        
        sa.Column('warnings', JSONB,
                  nullable=True,
                  comment='Array of warning messages during validation'),
        
        # Quality metrics
        sa.Column('quality_before', JSONB,
                  nullable=True,
                  comment='''Address quality before validation:
                  {
                    "completeness": 0.75,
                    "standardization": 0.65,
                    "geocoded": 0.0
                  }'''),
        
        sa.Column('quality_after', JSONB,
                  nullable=True,
                  comment='''Address quality after validation:
                  {
                    "completeness": 0.92,
                    "standardization": 0.88,
                    "geocoded": 0.89
                  }'''),
        
        sa.Column('quality_improvement', JSONB,
                  nullable=True,
                  comment='Calculated quality improvement delta'),
        
        # User tracking
        sa.Column('executed_by', UUID(as_uuid=True),
                  nullable=True,
                  comment='User ID who triggered the validation'),
        
        sa.Column('execution_mode', sa.VARCHAR(50),
                  nullable=True,
                  comment='How was it executed: api, scheduled, manual, batch, etc.'),
        
        # Cost tracking
        sa.Column('estimated_cost', sa.NUMERIC(10, 4),
                  nullable=True,
                  comment='Estimated cost for this validation (if applicable)'),
        
        sa.Column('cost_currency', sa.VARCHAR(3),
                  nullable=True,
                  comment='Currency code for cost (USD, EUR, etc.)'),
        
        # ⭐ NEW: Cost breakdown
        sa.Column('cost_breakdown', JSONB,
                  nullable=True,
                  comment='''Detailed cost breakdown:
                  {
                    "api_calls_cost": 2.45,
                    "cache_storage_cost": 0.05,
                    "processing_cost": 0.12,
                    "total_cost": 2.62,
                    "cost_per_address": 0.000327,
                    "currency": "USD"
                  }'''),
        
        # Audit trail
        sa.Column('created_at', TIMESTAMP(timezone=True),
                  server_default=sa.func.now(),
                  nullable=False,
                  comment='When this record was created'),
        
        sa.Column('created_by', UUID(as_uuid=True),
                  nullable=True,
                  comment='User who created this record'),
        
        # Additional metadata
        sa.Column('metadata', JSONB,
                  nullable=True,
                  comment='Additional metadata for extensibility'),
        
        # Version tracking
        sa.Column('validator_version', sa.VARCHAR(50),
                  nullable=True,
                  comment='Version of OSM validator used'),
        
        sa.Column('osm_data_version', sa.VARCHAR(50),
                  nullable=True,
                  comment='Version/date of OSM data used'),
        
        # Report generation
        sa.Column('report_generated', sa.BOOLEAN,
                  nullable=True,
                  server_default='false',
                  comment='Whether a validation report was generated'),
        
        sa.Column('report_path', sa.TEXT,
                  nullable=True,
                  comment='Path to generated validation report')
    )
    
    # Create indexes
    op.create_index('idx_osm_validation_results_file_id', 
                    'osm_validation_results', 
                    ['file_id'])
    
    op.create_index('idx_osm_validation_results_execution_id', 
                    'osm_validation_results', 
                    ['execution_id'])
    
    op.create_index('idx_osm_validation_results_execution_timestamp', 
                    'osm_validation_results', 
                    ['execution_timestamp'])
    
    op.create_index('idx_osm_validation_results_execution_status', 
                    'osm_validation_results', 
                    ['execution_status'])
    
    op.create_index('idx_osm_validation_results_validation_type', 
                    'osm_validation_results', 
                    ['validation_type'])
    
    op.create_index('idx_osm_validation_results_country_filter', 
                    'osm_validation_results', 
                    ['country_filter'])
    
    op.create_index('idx_osm_validation_results_file_status', 
                    'osm_validation_results', 
                    ['file_id', 'execution_status'])
    
    # ⭐ NEW: Performance monitoring index
    op.create_index('idx_osm_validation_results_performance', 
                    'osm_validation_results', 
                    ['execution_timestamp', 'execution_duration_ms'])
    
    # ⭐ NEW: API performance analysis index
    op.create_index('idx_osm_validation_results_api_performance', 
                    'osm_validation_results', 
                    ['execution_timestamp', 'api_average_response_time_ms'])


def downgrade():
    """Drop osm_validation_results table and all indexes"""
    
    op.drop_index('idx_osm_validation_results_api_performance', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_performance', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_file_status', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_country_filter', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_validation_type', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_execution_status', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_execution_timestamp', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_execution_id', 'osm_validation_results')
    op.drop_index('idx_osm_validation_results_file_id', 'osm_validation_results')
    
    op.drop_table('osm_validation_results')
