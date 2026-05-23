"""
Pydantic schemas for request validation and response serialization.
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from app.models.task import TaskPriority, TaskStatus


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class TaskCreateRequest(BaseModel):
    """Payload sent by the client to submit a new task."""

    task_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Name of the task to execute (e.g. 'process_data')",
        examples=["process_data"],
    )
    payload: Optional[dict[str, Any]] = Field(
        default=None,
        description="Arbitrary JSON payload forwarded to the worker",
    )
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM,
        description="Queue priority: HIGH, MEDIUM, or LOW",
    )

    @field_validator("task_name")
    @classmethod
    def task_name_must_be_registered(cls, v: str) -> str:
        """
        Whitelist of allowed task names.
        Extend this list as you register more Celery tasks.
        """
        allowed = {"process_data", "send_notification", "generate_report"}
        if v not in allowed:
            raise ValueError(
                f"Unknown task '{v}'. Allowed tasks: {sorted(allowed)}"
            )
        return v


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class TaskSubmitResponse(BaseModel):
    """Returned immediately after a task is enqueued."""

    task_id: str
    status: TaskStatus
    priority: TaskPriority
    message: str = "Task enqueued successfully"


class TaskStatusResponse(BaseModel):
    """Full task metadata returned by GET /tasks/{task_id}."""

    task_id: str
    task_name: str
    status: TaskStatus
    priority: TaskPriority
    retry_count: int
    worker_id: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    execution_time_ms: Optional[float]
    error_message: Optional[str]
    result: Optional[str]

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    """Paginated list of tasks."""

    total: int
    tasks: list[TaskStatusResponse]
