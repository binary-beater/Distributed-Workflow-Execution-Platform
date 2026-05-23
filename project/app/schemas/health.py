"""
Pydantic schemas for health and worker monitoring responses.
"""
from typing import Any, Optional
from pydantic import BaseModel


class ComponentHealth(BaseModel):
    """Status of a single infrastructure component."""

    status: str          # "ok" or "error"
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    """Overall system health returned by GET /health."""

    status: str          # "healthy" or "degraded"
    version: str
    components: dict[str, ComponentHealth]
    worker_count: int


class WorkerInfo(BaseModel):
    """Information about a single active Celery worker."""

    worker_id: str
    status: str
    active_tasks: list[dict[str, Any]]
    active_task_count: int


class WorkerListResponse(BaseModel):
    """List of all active workers returned by GET /workers."""

    total_workers: int
    workers: list[WorkerInfo]
