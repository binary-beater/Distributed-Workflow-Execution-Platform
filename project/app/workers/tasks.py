"""
Celery task definitions.

Each task:
  1. Updates DB status to RUNNING on start
  2. Executes the business logic
  3. Updates DB status to SUCCESS or FAILED on completion
  4. Retries automatically on failure (max 3 times, exponential backoff)
"""
import json
import time
import random
from datetime import datetime, timezone

from celery import Task as CeleryTask
from celery.exceptions import MaxRetriesExceededError

from app.workers.celery_app import celery_app
from app.core.logging_config import worker_logger
from app.core.config import settings
from app.db.session import SessionLocal
from app.models.task import Task, TaskStatus


# ---------------------------------------------------------------------------
# Helper — update task record in DB
# ---------------------------------------------------------------------------

def _update_task_in_db(task_id: str, **kwargs) -> None:
    """
    Open a short-lived DB session and update the task record.
    Designed to be called from within a Celery task.
    """
    db = SessionLocal()
    try:
        task = db.query(Task).filter(Task.task_id == task_id).first()
        if task is None:
            worker_logger.warning("Task %s not found in DB — skipping update", task_id)
            return
        for key, value in kwargs.items():
            setattr(task, key, value)
        db.commit()
        worker_logger.debug("Updated task %s: %s", task_id, kwargs)
    except Exception as exc:
        worker_logger.error("Failed to update task %s in DB: %s", task_id, exc)
        db.rollback()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Base task class — shared retry / error handling logic
# ---------------------------------------------------------------------------

class BaseWorkflowTask(CeleryTask):
    """
    Custom base class for all workflow tasks.
    Handles DB status transitions on retry and failure.
    """

    abstract = True

    def on_retry(self, exc, task_id, args, kwargs, einfo):
        worker_logger.warning(
            "Task %s retrying (attempt %d/%d): %s",
            task_id,
            self.request.retries,
            settings.MAX_RETRIES,
            exc,
        )
        _update_task_in_db(
            task_id,
            status=TaskStatus.RETRYING,
            retry_count=self.request.retries,
            error_message=str(exc),
        )

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        worker_logger.error("Task %s permanently failed: %s", task_id, exc)
        _update_task_in_db(
            task_id,
            status=TaskStatus.FAILED,
            completed_at=datetime.now(timezone.utc).replace(tzinfo=None),
            error_message=str(exc),
        )

    def on_success(self, retval, task_id, args, kwargs):
        worker_logger.info("Task %s succeeded with result: %s", task_id, retval)


# ---------------------------------------------------------------------------
# Task: process_data
# Simulates a data-processing job with configurable duration.
# ---------------------------------------------------------------------------

@celery_app.task(
    bind=True,
    base=BaseWorkflowTask,
    name="process_data",
    max_retries=settings.MAX_RETRIES,
    default_retry_delay=5,   # base delay in seconds (doubled each retry)
)
def process_data(self, payload: dict | None = None) -> dict:
    """
    Simulates a data processing job.

    payload keys (all optional):
      - duration_seconds (int): how long to sleep (default: random 2-8s)
      - fail (bool): force a failure to test retry logic
    """
    task_id = self.request.id
    worker_id = self.request.hostname
    payload = payload or {}

    worker_logger.info(
        "process_data started | task_id=%s worker=%s payload=%s",
        task_id, worker_id, payload,
    )

    # Mark as RUNNING in DB
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    _update_task_in_db(
        task_id,
        status=TaskStatus.RUNNING,
        started_at=started_at,
        worker_id=worker_id,
    )

    try:
        duration = int(payload.get("duration_seconds", random.randint(2, 8)))
        should_fail = bool(payload.get("fail", False))

        worker_logger.info("process_data | sleeping %ds | fail=%s", duration, should_fail)
        time.sleep(duration)

        if should_fail:
            raise ValueError("Forced failure requested in payload")

        result = {
            "processed": True,
            "duration_seconds": duration,
            "worker": worker_id,
        }

        completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        execution_ms = (completed_at - started_at).total_seconds() * 1000

        _update_task_in_db(
            task_id,
            status=TaskStatus.SUCCESS,
            completed_at=completed_at,
            execution_time_ms=execution_ms,
            result=json.dumps(result),
            error_message=None,
        )

        worker_logger.info(
            "process_data completed | task_id=%s | %.0fms", task_id, execution_ms
        )
        return result

    except Exception as exc:
        worker_logger.warning(
            "process_data error | task_id=%s | retries=%d | error=%s",
            task_id, self.request.retries, exc,
        )
        try:
            # Exponential backoff: 5s, 10s, 20s
            raise self.retry(exc=exc, countdown=5 * (2 ** self.request.retries))
        except MaxRetriesExceededError:
            worker_logger.error(
                "process_data max retries exceeded | task_id=%s", task_id
            )
            raise exc


# ---------------------------------------------------------------------------
# Task: send_notification
# Simulates sending an email / push notification.
# ---------------------------------------------------------------------------

@celery_app.task(
    bind=True,
    base=BaseWorkflowTask,
    name="send_notification",
    max_retries=settings.MAX_RETRIES,
    default_retry_delay=5,
)
def send_notification(self, payload: dict | None = None) -> dict:
    """
    Simulates sending a notification (email, SMS, push).

    payload keys (all optional):
      - recipient (str): target address
      - message (str): notification body
      - fail (bool): force failure for testing
    """
    task_id = self.request.id
    worker_id = self.request.hostname
    payload = payload or {}

    worker_logger.info(
        "send_notification started | task_id=%s worker=%s", task_id, worker_id
    )

    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    _update_task_in_db(
        task_id,
        status=TaskStatus.RUNNING,
        started_at=started_at,
        worker_id=worker_id,
    )

    try:
        should_fail = bool(payload.get("fail", False))
        time.sleep(random.uniform(0.5, 2.0))   # simulate network latency

        if should_fail:
            raise ConnectionError("Simulated notification service outage")

        result = {
            "sent": True,
            "recipient": payload.get("recipient", "user@example.com"),
            "message": payload.get("message", "Your task completed."),
            "worker": worker_id,
        }

        completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        execution_ms = (completed_at - started_at).total_seconds() * 1000

        _update_task_in_db(
            task_id,
            status=TaskStatus.SUCCESS,
            completed_at=completed_at,
            execution_time_ms=execution_ms,
            result=json.dumps(result),
        )

        return result

    except Exception as exc:
        try:
            raise self.retry(exc=exc, countdown=5 * (2 ** self.request.retries))
        except MaxRetriesExceededError:
            raise exc


# ---------------------------------------------------------------------------
# Task: generate_report
# Simulates a long-running report generation job.
# ---------------------------------------------------------------------------

@celery_app.task(
    bind=True,
    base=BaseWorkflowTask,
    name="generate_report",
    max_retries=settings.MAX_RETRIES,
    default_retry_delay=5,
)
def generate_report(self, payload: dict | None = None) -> dict:
    """
    Simulates generating a report (PDF, CSV, analytics).

    payload keys (all optional):
      - report_type (str): type of report
      - fail (bool): force failure for testing
    """
    task_id = self.request.id
    worker_id = self.request.hostname
    payload = payload or {}

    worker_logger.info(
        "generate_report started | task_id=%s worker=%s", task_id, worker_id
    )

    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    _update_task_in_db(
        task_id,
        status=TaskStatus.RUNNING,
        started_at=started_at,
        worker_id=worker_id,
    )

    try:
        should_fail = bool(payload.get("fail", False))
        report_type = payload.get("report_type", "summary")

        # Reports take longer — simulate 3-12 seconds
        duration = random.randint(3, 12)
        time.sleep(duration)

        if should_fail:
            raise RuntimeError("Report generation failed — data source unavailable")

        result = {
            "report_type": report_type,
            "duration_seconds": duration,
            "rows_processed": random.randint(100, 10000),
            "worker": worker_id,
        }

        completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        execution_ms = (completed_at - started_at).total_seconds() * 1000

        _update_task_in_db(
            task_id,
            status=TaskStatus.SUCCESS,
            completed_at=completed_at,
            execution_time_ms=execution_ms,
            result=json.dumps(result),
        )

        return result

    except Exception as exc:
        try:
            raise self.retry(exc=exc, countdown=5 * (2 ** self.request.retries))
        except MaxRetriesExceededError:
            raise exc
