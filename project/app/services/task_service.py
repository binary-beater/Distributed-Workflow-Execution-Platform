"""
Task service — business logic for task submission and status retrieval.
Sits between the API layer and the DB / Celery layers.
"""
import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import api_logger
from app.models.task import Task, TaskStatus, TaskPriority
from app.schemas.task import TaskCreateRequest, TaskSubmitResponse, TaskStatusResponse
from app.workers.celery_app import celery_app


# Map priority enum → queue name
PRIORITY_QUEUE_MAP: dict[TaskPriority, str] = {
    TaskPriority.HIGH: settings.HIGH_PRIORITY_QUEUE,
    TaskPriority.MEDIUM: settings.MEDIUM_PRIORITY_QUEUE,
    TaskPriority.LOW: settings.LOW_PRIORITY_QUEUE,
}


def submit_task(request: TaskCreateRequest, db: Session) -> TaskSubmitResponse:
    """
    Enqueue a task in Celery and persist its metadata to PostgreSQL.

    Steps:
      1. Determine the target queue from priority
      2. Send the task to Celery (returns immediately with a task_id)
      3. Persist a Task record in the DB with PENDING status
      4. Return the task_id to the caller
    """
    queue = PRIORITY_QUEUE_MAP[request.priority]
    payload_json = json.dumps(request.payload) if request.payload else None

    api_logger.info(
        "Submitting task | name=%s priority=%s queue=%s",
        request.task_name, request.priority, queue,
    )

    # Send to Celery — this is non-blocking
    celery_result = celery_app.send_task(
        request.task_name,
        kwargs={"payload": request.payload},
        queue=queue,
    )

    # Persist metadata
    task_record = Task(
        task_id=celery_result.id,
        task_name=request.task_name,
        status=TaskStatus.PENDING,
        priority=request.priority,
        retry_count=0,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        payload=payload_json,
    )
    db.add(task_record)
    db.commit()
    db.refresh(task_record)

    api_logger.info(
        "Task enqueued | task_id=%s queue=%s", celery_result.id, queue
    )

    return TaskSubmitResponse(
        task_id=celery_result.id,
        status=TaskStatus.PENDING,
        priority=request.priority,
    )


def get_task_status(task_id: str, db: Session) -> Optional[TaskStatusResponse]:
    """
    Retrieve full task metadata from PostgreSQL.
    Returns None if the task_id is not found.
    """
    task = db.query(Task).filter(Task.task_id == task_id).first()
    if task is None:
        api_logger.warning("Task not found | task_id=%s", task_id)
        return None

    return TaskStatusResponse.model_validate(task)


def list_tasks(
    db: Session,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[int, list[TaskStatusResponse]]:
    """
    Return a paginated list of tasks, optionally filtered by status/priority.
    Returns (total_count, tasks).
    """
    query = db.query(Task)

    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)

    total = query.count()
    tasks = (
        query.order_by(Task.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return total, [TaskStatusResponse.model_validate(t) for t in tasks]
