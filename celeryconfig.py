"""
Celery Configuration for DataForge AI - DASM Module

Redis-based broker configuration for distributed task processing.
Supports multiple worker pools for different task types.

IMPORTANT: This file should be placed in the project root: /celeryconfig.py

🔧 FIX (2026-01-20): Added missing queues for data_cleaning and osm_validation
"""
import os
from kombu import Queue

# ========================================
# Broker Configuration (Redis)
# ========================================
# Option 1: Use environment variables (recommended for production)
# Option 2: Use defaults (for development)

# Get Redis configuration from environment or use defaults
REDIS_HOST = os.getenv('REDIS_HOST', 'redis')
REDIS_PORT = os.getenv('REDIS_PORT', '6379')
REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', 'DataForgeAI2024!')
REDIS_DB_BROKER = os.getenv('REDIS_DB_BROKER', '1')
REDIS_DB_BACKEND = os.getenv('REDIS_DB_BACKEND', '2')

# Construct broker URL based on whether password exists
if REDIS_PASSWORD:
    broker_url = f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BROKER}'
    result_backend = f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BACKEND}'
else:
    # No password
    broker_url = f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BROKER}'
    result_backend = f'redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BACKEND}'

# Allow override via CELERY_BROKER_URL environment variable
broker_url = os.getenv('CELERY_BROKER_URL', broker_url)
result_backend = os.getenv('CELERY_RESULT_BACKEND', result_backend)

# ========================================
# Task Serialization
# ========================================
task_serializer = 'json'
result_serializer = 'json'
accept_content = ['json']
timezone = 'UTC'
enable_utc = True

# ========================================
# Worker Settings
# ========================================
worker_prefetch_multiplier = 4
worker_max_tasks_per_child = 1000
worker_send_task_events = True
task_send_sent_event = True

# ========================================
# Task Result Settings
# ========================================
result_expires = 3600  # Results expire after 1 hour
result_persistent = True
result_extended = True

# ========================================
# Task Routing (Queue Management)
# ========================================
task_routes = {
    # ════════════════════════════════════════════════════════════════
    # 🔧 FIX: Data Cleaning Tasks - Route to data_cleaning queue
    # ════════════════════════════════════════════════════════════════
    'data_cleaning.*': {'queue': 'data_cleaning'},
    'data_cleaning.clean_dataset': {'queue': 'data_cleaning'},
    'data_cleaning.batch_clean_files': {'queue': 'data_cleaning'},
    'data_cleaning.cleanup_old_files': {'queue': 'data_cleaning'},
    'src.workers.tasks.data_cleaning.*': {'queue': 'data_cleaning'},
    
    # ════════════════════════════════════════════════════════════════
    # 🔧 FIX: Address Enrichment / OSM Validation Tasks
    # ════════════════════════════════════════════════════════════════
    'tasks.address_enrichment.*': {'queue': 'osm_validation'},
    'tasks.address_enrichment.osm_validate': {'queue': 'osm_validation'},
    'src.workers.tasks.address_enrichment.*': {'queue': 'osm_validation'},
    
    # ════════════════════════════════════════════════════════════════
    # Transformation Tasks
    # ════════════════════════════════════════════════════════════════
    'tasks.transformation.*': {'queue': 'transformation'},
    'tasks.transformation.apply_rules_engine': {'queue': 'transformation'},
    
    # ════════════════════════════════════════════════════════════════
    # Profiling Tasks
    # ════════════════════════════════════════════════════════════════
    'src.workers.tasks.profiling.*': {'queue': 'profiling'},
    
    # ════════════════════════════════════════════════════════════════
    # Oracle Fusion Loader - Test tasks (Phase 1)
    # ════════════════════════════════════════════════════════════════
    'oracle_fusion.test_celery': {'queue': 'default'},
    'oracle_fusion.test_database': {'queue': 'default'},
    'oracle_fusion.test_models': {'queue': 'default'},
    'src.workers.tasks.oracle_fusion.test_tasks.test_celery': {'queue': 'default'},
    'src.workers.tasks.oracle_fusion.test_tasks.test_database': {'queue': 'default'},
    'src.workers.tasks.oracle_fusion.test_tasks.test_models': {'queue': 'default'},
    
    # Oracle Fusion Loader - Schema extraction tasks
    'oracle_fusion.schema_tasks.*': {'queue': 'schema_extraction'},
    'src.workers.tasks.oracle_fusion.schema_tasks.extract_schema_from_endpoint': {'queue': 'schema_extraction'},
    'src.workers.tasks.oracle_fusion.schema_tasks.extract_rest_schema': {'queue': 'schema_extraction'},
    'src.workers.tasks.oracle_fusion.schema_tasks.extract_soap_schema': {'queue': 'schema_extraction'},
    'src.workers.tasks.oracle_fusion.schema_tasks.generate_endpoint_template': {'queue': 'schema_extraction'},
    
    # Oracle Fusion Loader - Validation tasks
    'oracle_fusion.validation_tasks.*': {'queue': 'validation'},
    'src.workers.tasks.oracle_fusion.validation_tasks.validate_endpoint_configuration': {'queue': 'validation'},
    'src.workers.tasks.oracle_fusion.validation_tasks.test_endpoint_connectivity': {'queue': 'validation'},
    'src.workers.tasks.oracle_fusion.validation_tasks.validate_payload': {'queue': 'validation'},
    
    # Oracle Fusion Loader - Data load tasks
    'oracle_fusion.load_tasks.*': {'queue': 'data_load'},
    'src.workers.tasks.oracle_fusion.load_tasks.load_single_record': {'queue': 'data_load'},
    'src.workers.tasks.oracle_fusion.load_tasks.load_batch_records': {'queue': 'data_load'},
    'src.workers.tasks.oracle_fusion.load_tasks.execute_full_load': {'queue': 'data_load'},
    
    # Health check
    'tasks.health_check': {'queue': 'default'},

    # ════════════════════════════════════════════════════════════════
    # Teams Integration Tasks
    # ════════════════════════════════════════════════════════════════
    'teams.deliver_notification': {'queue': 'teams'},
    'teams.full_user_sync': {'queue': 'teams'},
    'teams.delta_user_sync': {'queue': 'teams'},
    'teams.sync_user_roles': {'queue': 'teams'},
    'teams.crosspost_shoutout': {'queue': 'teams'},
    'src.workers.tasks.teams_tasks.*': {'queue': 'teams'},

    # ════════════════════════════════════════════════════════════════
    # Mention Tasks
    # ════════════════════════════════════════════════════════════════
    'mentions.process': {'queue': 'mentions'},
    'mentions.deliver_teams': {'queue': 'mentions'},
    'mentions.deliver_inapp': {'queue': 'mentions'},
    'mentions.expand_group': {'queue': 'mentions'},
    'mentions.sync_read_status': {'queue': 'mentions'},
    'src.workers.tasks.mention_tasks.*': {'queue': 'mentions'},
}

# ========================================
# Queue Definitions - 🔧 FIX: Added ALL queues
# ========================================
task_queues = (
    # Core queues
    Queue('default', routing_key='default'),
    
    # 🔧 FIX: Added data_cleaning queue
    Queue('data_cleaning', routing_key='data_cleaning'),
    
    # 🔧 FIX: Added osm_validation queue
    Queue('osm_validation', routing_key='osm_validation'),
    
    # Transformation queue
    Queue('transformation', routing_key='transformation'),
    
    # Profiling queue
    Queue('profiling', routing_key='profiling'),
    
    # Oracle Fusion Loader queues
    Queue('schema_extraction', routing_key='schema_extraction'),
    Queue('validation', routing_key='validation'),
    Queue('data_load', routing_key='data_load'),

    # Teams Integration queue
    Queue('teams', routing_key='teams'),

    # Mentions queue
    Queue('mentions', routing_key='mentions'),
)

task_default_queue = 'default'
task_default_exchange = 'default'
task_default_exchange_type = 'direct'
task_default_routing_key = 'default'

# ========================================
# Rate Limiting
# ========================================
task_annotations = {
    # Data cleaning - moderate rate
    'data_cleaning.clean_dataset': {
        'rate_limit': '20/m'  # 20 cleaning tasks per minute
    },
    
    # OSM validation - rate limit to respect API limits
    'tasks.address_enrichment.osm_validate': {
        'rate_limit': '10/m'  # 10 OSM validation tasks per minute
    },
    
    # Limit data load tasks to avoid overwhelming Oracle Fusion
    'src.workers.tasks.oracle_fusion.load_tasks.load_single_record': {
        'rate_limit': '100/m'  # 100 requests per minute
    },
    'src.workers.tasks.oracle_fusion.load_tasks.load_batch_records': {
        'rate_limit': '50/m'  # 50 batch operations per minute
    },
    
    # Schema extraction is less frequent
    'src.workers.tasks.oracle_fusion.schema_tasks.extract_schema_from_endpoint': {
        'rate_limit': '10/h'  # 10 schema extractions per hour
    },

    # Teams notification delivery - respect Graph API rate limits
    'teams.deliver_notification': {
        'rate_limit': '100/m'  # 100 Teams notifications per minute
    },
}

# ========================================
# Task Time Limits
# ========================================
task_time_limit = 600  # 10 minutes hard limit
task_soft_time_limit = 540  # 9 minutes soft limit

# ========================================
# Task Retry Configuration
# ========================================
task_acks_late = True  # Acknowledge task only after completion
task_reject_on_worker_lost = True  # Reject tasks if worker crashes
task_track_started = True  # Track when tasks start

# ========================================
# Beat Schedule (Periodic Tasks)
# ========================================
beat_schedule = {
    # Clean up old files every 6 hours
    'cleanup-old-files': {
        'task': 'data_cleaning.cleanup_old_files',
        'schedule': 21600,  # 6 hours in seconds
    },
    # Teams delta user sync — every 15 minutes
    'teams-delta-user-sync': {
        'task': 'teams.delta_user_sync',
        'schedule': 900,  # 15 minutes in seconds
        'args': [],
    },
}

# ========================================
# Logging Configuration
# ========================================
worker_log_format = '[%(asctime)s: %(levelname)s/%(processName)s] %(message)s'
worker_task_log_format = '[%(asctime)s: %(levelname)s/%(processName)s] [%(task_name)s(%(task_id)s)] %(message)s'

# ========================================
# Performance Tuning
# ========================================
# Connection pool configuration
broker_pool_limit = 10
broker_connection_timeout = 4
broker_connection_retry = True
broker_connection_retry_on_startup = True
broker_connection_max_retries = 10

# Result backend pool configuration
result_backend_transport_options = {
    'visibility_timeout': 3600,
}

# ========================================
# Task Compression
# ========================================
task_compression = 'gzip'
result_compression = 'gzip'

# ========================================
# Monitoring & Debugging
# ========================================
task_send_sent_event = True
task_track_started = True
worker_send_task_events = True

# ========================================
# Worker Pool Configuration Examples
# ========================================
# Run a single worker that handles ALL queues:
# celery -A src.workers.celery_app worker -Q default,data_cleaning,osm_validation,transformation,profiling,schema_extraction,validation,data_load -n worker@%h -c 4

# Or run specialized workers:
# Pool 1: Default queue (general tasks)
# celery -A src.workers.celery_app worker -Q default -n default_worker@%h -c 4

# Pool 2: Data Cleaning (moderate concurrency)
# celery -A src.workers.celery_app worker -Q data_cleaning -n cleaning_worker@%h -c 4

# Pool 3: OSM Validation (low concurrency to respect rate limits)
# celery -A src.workers.celery_app worker -Q osm_validation -n osm_worker@%h -c 2

# Pool 4: Schema Extraction (CPU-intensive)
# celery -A src.workers.celery_app worker -Q schema_extraction -n schema_worker@%h -c 2

# Pool 5: Validation (I/O-bound)
# celery -A src.workers.celery_app worker -Q validation -n validation_worker@%h -c 4

# Pool 6: Data Load (parallel processing)
# celery -A src.workers.celery_app worker -Q data_load -n load_worker@%h -c 10
