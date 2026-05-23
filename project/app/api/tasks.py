"""
Task API router — handles task submission and status queries.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.logging_config import api_logger
from app.db.session import get_db
from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import (
    TaskCreateRequest,
    TaskListResponse,
    TaskStatusResponse,
    TaskSubmitResponse,
)
from app.services.task_service import get_task_status, list_tasks, submit_task

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "",
    response_model=TaskSubmitResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new task",
    description=(
        "Enqueue a task for asynchronous execution. "
        "Returns a task_id immediately — use GET /tasks/{task_id} to poll status."
    ),
)
def create_task(
    request: TaskCreateRequest,
    db: Session = Depends(get_db),
) -> TaskSubmitResponse:
    """
    Submit a task to the distributed queue.

    - **task_name**: must be one of `process_data`, `send_notification`, `generate_report`
    - **payload**: optional JSON object forwarded to the worker
    - **priority**: `HIGH`, `MEDIUM` (default), or `LOW`
    """
    api_logger.info(
        "POST /tasks | task_name=%s priority=%s",
        request.task_name, request.priority,
    )
    try:
        return submit_task(request, db)
    except Exception as exc:
        api_logger.error("Failed to submit task: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to enqueue task: {exc}",
        )


@router.get(
    "/{task_id}",
    response_model=TaskStatusResponse,
    summary="Get task status",
    description="Retrieve full metadata and current status for a specific task.",
)
def get_task(
    task_id: str,
    db: Session = Depends(get_db),
) -> TaskStatusResponse:
    """
    Poll the status of a submitted task.

    Possible statuses: `PENDING` → `RUNNING` → `SUCCESS` | `FAILED` | `RETRYING`
    """
    api_logger.info("GET /tasks/%s", task_id)
    task = get_task_status(task_id, db)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task '{task_id}' not found.",
        )
    return task


@router.get(
    "",
    response_model=TaskListResponse,
    summary="List tasks",
    description="Return a paginated list of tasks, optionally filtered by status or priority.",
)
def list_all_tasks(
    status_filter: Optional[TaskStatus] = Query(
        default=None, alias="status", description="Filter by task status"
    ),
    priority_filter: Optional[TaskPriority] = Query(
        default=None, alias="priority", description="Filter by priority"
    ),
    limit: int = Query(default=50, ge=1, le=200, description="Max results to return"),
    offset: int = Query(default=0, ge=0, description="Number of results to skip"),
    db: Session = Depends(get_db),
) -> TaskListResponse:
    """
    List all tasks with optional filtering and pagination.
    """
    api_logger.info(
        "GET /tasks | status=%s priority=%s limit=%d offset=%d",
        status_filter, priority_filter, limit, offset,
    )
    total, tasks = list_tasks(db, status_filter, priority_filter, limit, offset)
    return TaskListResponse(total=total, tasks=tasks)
