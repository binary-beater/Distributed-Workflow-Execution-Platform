"""
Monitoring API router — health checks and worker inspection.
"""
from fastapi import APIRouter

from app.core.logging_config import api_logger
from app.schemas.health import HealthResponse, WorkerListResponse
from app.services.health_service import get_health, get_workers

router = APIRouter(tags=["Monitoring"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="System health check",
    description=(
        "Returns the health status of Redis, PostgreSQL, and active Celery workers. "
        "Use this endpoint for liveness/readiness probes."
    ),
)
def health_check() -> HealthResponse:
    """
    Check the health of all system components.

    Returns `status: healthy` only when both Redis and PostgreSQL are reachable.
    """
    api_logger.info("GET /health")
    return get_health()


@router.get(
    "/workers",
    response_model=WorkerListResponse,
    summary="List active workers",
    description="Returns all currently active Celery workers and their running tasks.",
)
def list_workers() -> WorkerListResponse:
    """
    Inspect active Celery workers via the Celery inspect API.

    Shows each worker's ID, active task count, and task details.
    """
    api_logger.info("GET /workers")
    return get_workers()
