"""
Health service — checks Redis, PostgreSQL, and Celery worker connectivity.
"""
import redis as redis_lib
from sqlalchemy import text

from app.core.config import settings
from app.core.logging_config import api_logger
from app.db.session import SessionLocal
from app.schemas.health import (
    ComponentHealth,
    HealthResponse,
    WorkerInfo,
    WorkerListResponse,
)
from app.workers.celery_app import celery_app


def check_redis() -> ComponentHealth:
    """Ping Redis and return its health status."""
    try:
        client = redis_lib.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        client.ping()
        return ComponentHealth(status="ok")
    except Exception as exc:
        api_logger.error("Redis health check failed: %s", exc)
        return ComponentHealth(status="error", detail=str(exc))


def check_postgres() -> ComponentHealth:
    """Run a trivial query against PostgreSQL to verify connectivity."""
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return ComponentHealth(status="ok")
    except Exception as exc:
        api_logger.error("PostgreSQL health check failed: %s", exc)
        return ComponentHealth(status="error", detail=str(exc))
    finally:
        db.close()


def get_active_workers() -> list[dict]:
    """
    Query Celery's inspect API for active workers.
    Returns an empty list if no workers respond within the timeout.
    """
    try:
        inspector = celery_app.control.inspect(timeout=2.0)
        active = inspector.active() or {}
        return [
            {"worker_id": worker_id, "active_tasks": tasks}
            for worker_id, tasks in active.items()
        ]
    except Exception as exc:
        api_logger.warning("Could not inspect workers: %s", exc)
        return []


def get_health() -> HealthResponse:
    """Aggregate health of all system components."""
    from app.core.config import settings as cfg

    redis_health = check_redis()
    postgres_health = check_postgres()
    workers = get_active_workers()

    overall = (
        "healthy"
        if redis_health.status == "ok" and postgres_health.status == "ok"
        else "degraded"
    )

    return HealthResponse(
        status=overall,
        version=cfg.APP_VERSION,
        components={
            "redis": redis_health,
            "postgres": postgres_health,
        },
        worker_count=len(workers),
    )


def get_workers() -> WorkerListResponse:
    """Return detailed information about all active Celery workers."""
    raw_workers = get_active_workers()

    worker_infos = [
        WorkerInfo(
            worker_id=w["worker_id"],
            status="active",
            active_tasks=w["active_tasks"],
            active_task_count=len(w["active_tasks"]),
        )
        for w in raw_workers
    ]

    return WorkerListResponse(
        total_workers=len(worker_infos),
        workers=worker_infos,
    )
