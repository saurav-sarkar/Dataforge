"""
DFSecure — Celery Configuration
Reuses the same Redis instance as DASM but with separate databases.
- Broker: Redis DB 6 (DASM=1, DFMiner=3)
- Result backend: Redis DB 7 (DASM=2, DFMiner=4)
- Beat schedule: poll ESS jobs, expire stale approvals
"""
import os

from celery.schedules import crontab
from kombu import Queue

# ─── Redis Connection ──────────────────────────────────────────────────────────
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")
REDIS_DB_BROKER = os.getenv("DFSECURE_REDIS_DB_BROKER", "6")
REDIS_DB_BACKEND = os.getenv("DFSECURE_REDIS_DB_BACKEND", "7")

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
worker_prefetch_multiplier = 1
worker_max_tasks_per_child = 200
worker_send_task_events = True
task_send_sent_event = True

# ─── Time Limits ───────────────────────────────────────────────────────────────
task_time_limit = int(os.getenv("DFSECURE_TASK_TIME_LIMIT", "600"))
task_soft_time_limit = int(os.getenv("DFSECURE_TASK_SOFT_TIME_LIMIT", "540"))
task_track_started = True

# ─── Result Settings ───────────────────────────────────────────────────────────
result_expires = 3600
result_extended = True

# ─── Queues ────────────────────────────────────────────────────────────────────
task_queues = (
    Queue("dfsecure", routing_key="dfsecure"),
)
task_default_queue = "dfsecure"
task_default_routing_key = "dfsecure"

# ─── Task Modules ─────────────────────────────────────────────────────────────
include = []

# ─── Task Routing ──────────────────────────────────────────────────────────────
task_routes = {}

# ─── Celery Beat Schedule ──────────────────────────────────────────────────────
beat_schedule = {
    "poll-ess-jobs-every-60s": {
        "task": "dfsecure.poll_ess_jobs",
        "schedule": 60.0,
    },
    "expire-stale-approvals-hourly": {
        "task": "dfsecure.expire_approvals",
        "schedule": crontab(minute=0),
    },
    "scheduled-compliance-scans-daily": {
        "task": "dfsecure.run_scheduled_scans",
        "schedule": crontab(hour=2, minute=0),  # 02:00 UTC daily
    },
    # v2 Phase 1 — Notification email queue
    "process-notification-emails-every-60s": {
        "task": "dfsecure.process_notification_emails",
        "schedule": 60.0,
    },
    # v2 Phase 1 — Continuous Monitoring
    "continuous-monitoring-every-5m": {
        "task": "dfsecure.continuous_monitoring",
        "schedule": crontab(minute="*/5"),
    },
    # v2 Phase 1 — Time-Bound Role Assignments
    "expire-role-assignments-every-15m": {
        "task": "dfsecure.expire_role_assignments",
        "schedule": crontab(minute="*/15"),
    },
    "warn-expiring-roles-daily": {
        "task": "dfsecure.warn_expiring_roles",
        "schedule": crontab(hour=6, minute=0),  # 06:00 UTC daily
    },
    # v2 Phase 1 — JML Leaver Detection
    "jml-leaver-check-every-6h": {
        "task": "dfsecure.jml_leaver_check",
        "schedule": crontab(hour="*/6", minute=30),  # Every 6h at :30
    },
    # v2 Phase 2 — Dormant Role Detection
    "detect-dormant-roles-daily": {
        "task": "dfsecure.detect_dormant_roles",
        "schedule": crontab(hour=4, minute=0),  # 04:00 UTC daily
    },
    # v2 Phase 3 — Elevated Access Session Expiry
    "expire-elevated-sessions-every-5m": {
        "task": "dfsecure.expire_elevated_sessions",
        "schedule": crontab(minute="*/5"),
    },
    # v2 Phase 2 — Auto-Advance Stale Approval Stages
    "auto-advance-stale-stages-every-30m": {
        "task": "dfsecure.auto_advance_stale_stages",
        "schedule": crontab(minute="*/30"),
    },
}

# ─── Retry Policy ──────────────────────────────────────────────────────────────
task_acks_late = True
task_reject_on_worker_lost = True
