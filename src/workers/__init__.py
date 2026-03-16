"""
Workers Package
Exposes the Celery application for background task processing.

Usage:
    from src.workers import celery_app
"""

from .celery_app import celery_app, test_task

__all__ = [
    "celery_app",
    "test_task",
]
