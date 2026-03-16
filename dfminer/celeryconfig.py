"""
DFMiner — Celery Configuration
Reuses the same Redis instance as DASM but with separate databases.
- Broker: Redis DB 3 (DASM uses DB 1)
- Result backend: Redis DB 4 (DASM uses DB 2)
- Beat schedule: schema refresh every 24 hours
"""
import os

from celery.schedules import crontab
from kombu import Queue

# ─── Redis Connection ──────────────────────────────────────────────────────────
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
REDIS_DB_BROKER = os.getenv("DFMINER_REDIS_DB_BROKER", "3")
REDIS_DB_BACKEND = os.getenv("DFMINER_REDIS_DB_BACKEND", "4")

if REDIS_PASSWORD:
    broker_url = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BROKER}"
    result_backend = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BACKEND}"
else:
    broker_url = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BROKER}"
    result_backend = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB_BACKEND}"

# ─── Serialization ─────────────────────────────────────────────────────────────
task_serializer = "json"
result_serializer = "json"
accept_content = ["json"]
timezone = "UTC"
enable_utc = True

# ─── Worker Settings ───────────────────────────────────────────────────────────
worker_prefetch_multiplier = 1  # One task at a time per worker process
worker_max_tasks_per_child = 200
worker_send_task_events = True
task_send_sent_event = True

# ─── Time Limits ───────────────────────────────────────────────────────────────
# DFMiner queries can be long (Oracle Fusion BIP can be slow)
task_time_limit = int(os.getenv("DFMINER_TASK_TIME_LIMIT", "600"))  # 10 min hard
task_soft_time_limit = int(os.getenv("DFMINER_TASK_SOFT_TIME_LIMIT", "540"))  # 9 min soft
task_track_started = True

# ─── Result Settings ───────────────────────────────────────────────────────────
result_expires = 3600  # Results expire after 1 hour
result_extended = True  # Include task name, args, kwargs in result

# ─── Queues ────────────────────────────────────────────────────────────────────
task_queues = (
    Queue("dfminer", routing_key="dfminer"),
)
task_default_queue = "dfminer"
task_default_routing_key = "dfminer"

# ─── Task Modules ─────────────────────────────────────────────────────────────
# Explicit imports — autodiscover only finds 'tasks.py', our files are named differently
include = [
    "src.workers.query_tasks",
    "src.workers.schema_tasks",
    "src.workers.training_tasks",
    "src.workers.extraction_tasks",
]

# ─── Task Routing ──────────────────────────────────────────────────────────────
task_routes = {
    "dfminer.execute_query": {"queue": "dfminer"},
    "dfminer.refresh_all_schemas": {"queue": "dfminer"},
    "dfminer.train_schema": {"queue": "dfminer"},
    "dfminer.train_saved_queries": {"queue": "dfminer"},
    "dfminer.train_from_history": {"queue": "dfminer"},
    "dfminer.reembed_all": {"queue": "dfminer"},
    "dfminer.train_vanna_all": {"queue": "dfminer"},
    "dfminer.extract_source_table": {"queue": "dfminer"},
}

# ─── Rate Limiting ─────────────────────────────────────────────────────────────
task_annotations = {
    "dfminer.execute_query": {"rate_limit": "30/m"},
    "dfminer.reembed_all": {"rate_limit": "1/h"},
    "dfminer.train_vanna_all": {"rate_limit": "1/h"},
    "dfminer.extract_source_table": {"rate_limit": "10/m"},
}

# ─── Celery Beat Schedule ──────────────────────────────────────────────────────
# Embedded beat scheduler (-B flag on worker). Runs schema cache refresh daily.
beat_schedule = {
    "refresh-schema-cache-daily": {
        "task": "dfminer.refresh_all_schemas",
        "schedule": crontab(
            hour=int(os.getenv("DFMINER_SCHEMA_REFRESH_HOUR", "3")),
            minute=0,
        ),
        "options": {"queue": "dfminer"},
    },
    "vanna-train-daily": {
        "task": "dfminer.train_vanna_all",
        "schedule": crontab(
            hour=int(os.getenv("DFMINER_VANNA_TRAIN_HOUR", "4")),
            minute=0,
        ),
        "options": {"queue": "dfminer"},
    },
    "reembed-approved-corpus-weekly": {
        "task": "dfminer.reembed_all",
        "schedule": crontab(
            hour=int(os.getenv("DFMINER_REEMBED_HOUR", "4")),
            minute=0,
            day_of_week="sunday",
        ),
        "options": {"queue": "dfminer"},
    },
}

# ─── Retry Policy ──────────────────────────────────────────────────────────────
task_acks_late = True  # Acknowledge after completion (more reliable)
task_reject_on_worker_lost = True  # Reject task if worker crashes
