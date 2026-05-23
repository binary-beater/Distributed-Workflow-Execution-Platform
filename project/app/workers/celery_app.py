"""
Celery application factory.
Configures the broker, result backend, queues, and retry defaults.
"""
from celery import Celery

from app.core.config import settings

# ---------------------------------------------------------------------------
# Create the Celery app
# ---------------------------------------------------------------------------
celery_app = Celery(
    "workflow_platform",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],   # auto-discover task modules
)

# ---------------------------------------------------------------------------
# Celery configuration
# ---------------------------------------------------------------------------
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Result expiry — keep results in Redis for 24 hours
    result_expires=86400,

    # Acknowledge tasks only after they complete (safer for retries)
    task_acks_late=True,

    # Reject tasks that were not acknowledged (e.g. worker crash)
    task_reject_on_worker_lost=True,

    # Concurrency is set via CLI flag in docker-compose, but we set a default
    worker_concurrency=settings.WORKER_CONCURRENCY,

    # Priority queues — workers will consume in this order
    task_queues={
        settings.HIGH_PRIORITY_QUEUE: {"exchange": settings.HIGH_PRIORITY_QUEUE},
        settings.MEDIUM_PRIORITY_QUEUE: {"exchange": settings.MEDIUM_PRIORITY_QUEUE},
        settings.LOW_PRIORITY_QUEUE: {"exchange": settings.LOW_PRIORITY_QUEUE},
    },
    task_default_queue=settings.MEDIUM_PRIORITY_QUEUE,

    # Route tasks to queues based on priority (set at submission time)
    task_routes={},

    # Worker sends task events so Flower can monitor them
    worker_send_task_events=True,
    task_send_sent_event=True,
)
