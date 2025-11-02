"""Celery application configuration for async task processing."""
import os
from celery import Celery
from app.core.config import settings

# Celery configuration
celery_app = Celery(
    "statw_processing",
    broker=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
    backend=f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
    include=[
        "app.services.processing.tasks",
        "app.services.processing.background_tasks",
        "app.services.processing.cache_tasks",
    ]
)

# Celery configuration from settings
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    result_expires=3600,  # 1 hour
    task_reject_on_worker_lost=True,
    task_acks_late=True,
    worker_send_task_events=True,
    task_send_sent_event=True,
)

# Celery Beat configuration for periodic tasks
celery_app.conf.beat_schedule = {
    "cleanup-expired-cache": {
        "task": "app.services.processing.cache_tasks.cleanup_expired_cache",
        "schedule": 300.0,  # Every 5 minutes
    },
    "recalculate-stats": {
        "task": "app.services.processing.background_tasks.recalculate_daily_stats",
        "schedule": 1800.0,  # Every 30 minutes
    },
    "monitor-task-health": {
        "task": "app.services.processing.background_tasks.monitor_task_health",
        "schedule": 60.0,  # Every minute
    },
}

# Create celery instance
celery = celery_app

if __name__ == "__main__":
    celery.start()