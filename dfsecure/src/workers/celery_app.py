"""
DFSecure — Celery Application
Reuses the existing Redis infrastructure from DataForgeAI stack.
"""
import logging
import sys
from pathlib import Path

from celery import Celery

logger = logging.getLogger(__name__)

# Ensure project root is on PYTHONPATH
project_root = Path(__file__).resolve().parent.parent.parent  # dfsecure/
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# ─── Create Celery App ─────────────────────────────────────────────────────────
celery_app = Celery("dfsecure_worker")

# Load config from celeryconfig.py
celeryconfig_path = project_root / "celeryconfig.py"
if celeryconfig_path.exists():
    try:
        celery_app.config_from_object("celeryconfig")
        logger.info("DFSecure Celery: loaded celeryconfig.py")
    except Exception as e:
        logger.warning("DFSecure Celery: failed to load celeryconfig.py: %s", e)
        celery_app.conf.update(
            broker_url="redis://redis:6379/6",
            result_backend="redis://redis:6379/7",
            task_serializer="json",
            result_serializer="json",
            accept_content=["json"],
            timezone="UTC",
            enable_utc=True,
            task_track_started=True,
        )
else:
    logger.warning("DFSecure Celery: celeryconfig.py not found, using inline defaults")
    celery_app.conf.update(
        broker_url="redis://redis:6379/6",
        result_backend="redis://redis:6379/7",
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
    )

celery_app.autodiscover_tasks(["src.workers"], force=True)

logger.info("DFSecure Celery app initialized (broker=%s)", celery_app.conf.broker_url)
