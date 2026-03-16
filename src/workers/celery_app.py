"""
DataForge AI - DASM Module
Celery Application Configuration

This file initializes the Celery app and loads configuration from celeryconfig.py
with fallback to inline configuration if celeryconfig.py is not found.

🔧 FIX (2026-01-20): Added fallback inline configuration when celeryconfig.py not found
"""
import os
import sys
from pathlib import Path
from celery import Celery

# ========================================
# Path Setup - CORRECTED
# ========================================
# Current file: /app/src/workers/celery_app.py
# Project root: /app (go up 2 levels, not 3)
current_file = Path(__file__).resolve()
project_root = current_file.parent.parent.parent  # src/workers -> src -> app
sys.path.insert(0, str(project_root))

# Verify path setup
print(f"🔧 Celery App Path Setup:")
print(f"   Current file: {current_file}")
print(f"   Project root: {project_root}")
print(f"   celeryconfig should be at: {project_root / 'celeryconfig.py'}")

# ========================================
# Celery App Initialization
# ========================================
celery_app = Celery("dasm_worker")

# ========================================
# Load configuration - WITH FALLBACK
# ========================================
# Try to load from celeryconfig.py first, fallback to inline config

# Check if celeryconfig.py exists BEFORE trying to load
celeryconfig_path = project_root / 'celeryconfig.py'
if celeryconfig_path.exists():
    try:
        celery_app.config_from_object('celeryconfig')
        print("✅ celeryconfig.py loaded successfully")
    except Exception as e:
        print(f"⚠️  Error loading celeryconfig.py: {e}")
        print(f"   Falling back to inline configuration...")
        _use_fallback_config = True
else:
    print(f"⚠️  celeryconfig.py not found at {celeryconfig_path}")
    print(f"   Using fallback inline configuration...")
    _use_fallback_config = True

# Apply fallback config if needed
if not celeryconfig_path.exists() or '_use_fallback_config' in dir():
    # ════════════════════════════════════════════════════════════════
    # 🔧 FALLBACK: Inline Configuration
    # ════════════════════════════════════════════════════════════════
    
    # IMPORTANT: Set _config_source to None to prevent later re-import attempts
    celery_app._config_source = None
    
    celery_app.conf.update(
        # Broker and Backend (use environment variables or defaults)
        broker_url=os.getenv('CELERY_BROKER_URL', 'redis://:DataForgeAI2024!@redis:6379/1'),
        result_backend=os.getenv('CELERY_RESULT_BACKEND', 'redis://:DataForgeAI2024!@redis:6379/2'),
        
        # Serialization
        task_serializer='json',
        result_serializer='json',
        accept_content=['json'],
        
        # Timezone
        timezone='UTC',
        enable_utc=True,
        
        # Task execution settings
        task_track_started=True,
        task_time_limit=3600,  # 1 hour max
        task_soft_time_limit=3300,  # 55 minutes soft limit
        
        # Worker settings
        worker_prefetch_multiplier=1,  # One task at a time for heavy tasks
        worker_concurrency=int(os.getenv('CELERY_CONCURRENCY', '4')),
        
        # Reliability
        task_acks_late=True,  # Acknowledge after completion
        task_reject_on_worker_lost=True,
        
        # Result settings
        result_expires=86400,  # 24 hours
        
        # Queue configuration
        task_default_queue='default',
        
        # Task routing
        task_routes={
            'src.workers.tasks.data_cleaning.*': {'queue': 'data_cleaning'},
            'src.workers.tasks.address_enrichment.*': {'queue': 'osm_validation'},
            'src.workers.tasks.oracle_fusion.*': {'queue': 'data_load'},
            'oracle_fusion.load_execution.*': {'queue': 'data_load'},
            'oracle_fusion.orchestration.*': {'queue': 'data_load'},
            'src.workers.tasks.profiling.*': {'queue': 'profiling'},
            'src.workers.tasks.promotion.*': {'queue': 'promotion'},
            'src.workers.tasks.rule_execution.*': {'queue': 'rule_execution'},
            'tasks.transformation.*': {'queue': 'rule_execution'},
            'snapshot_extraction.*': {'queue': 'rule_execution'},
            'mapping_execution.*': {'queue': 'mapping_execution'},
            'ai_mapping.*': {'queue': 'mapping_execution'},
            'src.workers.oracle_discovery_worker.*': {'queue': 'discovery'},
            'src.workers.tasks.teams_tasks.*': {'queue': 'teams'},
            'src.workers.tasks.email_tasks.*': {'queue': 'email'},
            'src.workers.tasks.mention_tasks.*': {'queue': 'mentions'},
        },
    )
    print("✅ Fallback inline configuration loaded successfully")

# ========================================
# Task Auto-Discovery
# ========================================
celery_app.autodiscover_tasks([
    'src.workers',
    'src.workers.tasks',
    'src.workers.tasks.data_cleaning',
    'src.workers.tasks.address_enrichment',
    'src.workers.tasks.oracle_fusion',
    'src.workers.tasks.mapping_execution',
    'src.workers.tasks.ai_mapping_tasks',
    'src.workers.oracle_discovery_worker',
    'src.workers.tasks.teams_tasks',
    'src.workers.tasks.email_tasks',
    'src.workers.tasks.mention_tasks',
    'src.workers.tasks.profiling',
    'src.workers.tasks.promotion',
    'src.workers.tasks.rule_execution',
], force=True)


@celery_app.on_after_configure.connect
def log_discovered_tasks(sender, **kwargs):
    """Log all discovered tasks on startup"""
    tasks = list(sender.tasks.keys())
    celery_tasks = [t for t in tasks if not t.startswith('celery.')]
    print("=" * 60)
    print(f"📋 Discovered {len(celery_tasks)} application tasks:")
    for task in sorted(celery_tasks):
        print(f"   • {task}")
    print("=" * 60)
    
    
# ========================================
# Import Tasks to Register Them
# ========================================
# Import Oracle Fusion Loader tasks (Phase 1)
try:
    from src.workers.tasks.oracle_fusion.test_tasks import (
        test_celery,
        test_database,
        test_models,
    )
    print("✅ Oracle Fusion test tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Oracle Fusion test tasks not yet available: {e}")

# Import Data Cleaning tasks
try:
    from src.workers.tasks.data_cleaning.cleaning_tasks import clean_dataset_task
    print("✅ Data Cleaning tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Data Cleaning tasks not yet available: {e}")

# Import Address Enrichment / OSM Validation tasks
try:
    from src.workers.tasks.address_enrichment import osm_validate_task
    print("✅ Address Enrichment tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Address Enrichment tasks not yet available: {e}")

# Import Oracle Discovery tasks
try:
    from src.workers.oracle_discovery_worker import execute_discovery_task
    print("✅ Oracle Discovery tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Oracle Discovery tasks not yet available: {e}")

# Import Teams Integration tasks
try:
    from src.workers.tasks.teams_tasks import (
        deliver_teams_notification,
        full_user_sync,
        delta_user_sync,
        sync_user_roles,
        crosspost_shoutout_to_teams,
    )
    print("✅ Teams Integration tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Teams Integration tasks not yet available: {e}")

# Import Email Notification tasks
try:
    from src.workers.tasks.email_tasks import deliver_email_notification
    print("✅ Email Notification tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Email Notification tasks not yet available: {e}")

# Import Mention tasks
try:
    from src.workers.tasks.mention_tasks import (
        process_mentions,
        deliver_mention_teams,
        deliver_mention_inapp,
        expand_group_mention,
        sync_mention_read_status,
    )
    print("✅ Mention tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Mention tasks not yet available: {e}")

# Import Qualification / Profiling tasks
try:
    from src.workers.tasks.profiling.qualification_tasks import qualify_file_task, qualify_batch_task
    print("✅ Qualification/Profiling tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Qualification/Profiling tasks not yet available: {e}")

# Import File Promotion tasks
try:
    from src.workers.tasks.promotion.promotion_tasks import promote_file_task
    print("✅ File Promotion tasks imported successfully")
except ImportError as e:
    print(f"⚠️  File Promotion tasks not yet available: {e}")

# Import Rule Execution tasks
try:
    from src.workers.tasks.rule_execution.rule_execution_tasks import execute_rules_on_source_table_task
    print("✅ Rule Execution tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Rule Execution tasks not yet available: {e}")

# Import Mapping Execution tasks (Phase 5A)
try:
    from src.workers.tasks.mapping_execution.execution_tasks import execute_mapping_task
    print("✅ Mapping Execution tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Mapping Execution tasks not yet available: {e}")

# Import Load Execution tasks (Phase 5B)
try:
    from src.workers.tasks.oracle_fusion.load_execution_task import execute_oracle_load_task
    print("✅ Load Execution tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Load Execution tasks not yet available: {e}")

# Import Load Orchestration tasks (Phase 6)
try:
    from src.workers.tasks.oracle_fusion.orchestration_task import orchestrate_entity_load_task
    print("✅ Load Orchestration tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Load Orchestration tasks not yet available: {e}")

# Import AI Mapping tasks (Phase 5B — Week 21)
try:
    from src.workers.tasks.ai_mapping_tasks import bulk_suggest_task
    print("✅ AI Mapping tasks imported successfully")
except ImportError as e:
    print(f"⚠️  AI Mapping tasks not yet available: {e}")

# Import Snapshot Extraction tasks (Phase 7)
try:
    from src.workers.tasks.snapshot_extraction_task import extract_fusion_snapshot_task
    print("✅ Snapshot Extraction tasks imported successfully")
except ImportError as e:
    print(f"⚠️  Snapshot Extraction tasks not yet available: {e}")


# ========================================
# Test Task (Keep for backward compatibility)
# ========================================
@celery_app.task
def test_task():
    """Test task - legacy compatibility"""
    return "Celery is working!"


# ========================================
# Health Check Task
# ========================================
@celery_app.task(name='tasks.health_check', bind=True)
def health_check(self):
    """Simple health check task for monitoring."""
    return {
        'status': 'ok',
        'worker_id': self.request.hostname,
        'task_id': self.request.id,
    }


# ========================================
# Celery App Ready
# ========================================
if __name__ == '__main__':
    print("=" * 60)
    print("DataForge AI - Celery Worker Configuration")
    print("=" * 60)
    print(f"Broker: {celery_app.conf.broker_url}")
    print(f"Backend: {celery_app.conf.result_backend}")
    
    # Safe access to task_queues (may not exist in fallback config)
    task_queues = getattr(celery_app.conf, 'task_queues', None)
    if task_queues:
        print(f"Queues: {[q.name for q in task_queues]}")
    else:
        print(f"Queues: Using default queue routing")
    
    task_routes = getattr(celery_app.conf, 'task_routes', {})
    print(f"Task Routes: {len(task_routes)} routes configured")
    print("=" * 60)
    celery_app.start()
