# -----------------------------------------------------------------------
# LEGACY WORKER ENTRY POINT — kept for backwards compatibility only.
# The Celery app has been refactored into app/workers/.
#
# New entry point:  app/workers/celery_app.py
# Run with:         celery -A app.workers.celery_app.celery_app worker
# -----------------------------------------------------------------------
from app.workers.celery_app import celery_app  # noqa: F401
from app.workers.tasks import process_data, send_notification, generate_report  # noqa: F401
