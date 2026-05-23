"""
Tests for health and worker monitoring endpoints.
"""
from unittest.mock import patch, MagicMock


def test_health_endpoint(test_app):
    """GET /api/v1/health should return system health."""
    with patch("app.services.health_service.check_redis") as mock_redis, \
         patch("app.services.health_service.check_postgres") as mock_pg, \
         patch("app.services.health_service.get_active_workers") as mock_workers:

        from app.schemas.health import ComponentHealth
        mock_redis.return_value = ComponentHealth(status="ok")
        mock_pg.return_value = ComponentHealth(status="ok")
        mock_workers.return_value = [{"worker_id": "worker@host", "active_tasks": []}]

        response = test_app.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "components" in data
        assert "worker_count" in data


def test_health_degraded(test_app):
    """GET /api/v1/health should return degraded when Redis is down."""
    with patch("app.services.health_service.check_redis") as mock_redis, \
         patch("app.services.health_service.check_postgres") as mock_pg, \
         patch("app.services.health_service.get_active_workers") as mock_workers:

        from app.schemas.health import ComponentHealth
        mock_redis.return_value = ComponentHealth(status="error", detail="Connection refused")
        mock_pg.return_value = ComponentHealth(status="ok")
        mock_workers.return_value = []

        response = test_app.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "degraded"


def test_workers_endpoint(test_app):
    """GET /api/v1/workers should return worker list."""
    with patch("app.services.health_service.get_active_workers") as mock_workers:
        mock_workers.return_value = [
            {"worker_id": "celery@worker-1", "active_tasks": []},
            {"worker_id": "celery@worker-2", "active_tasks": [{"id": "abc123"}]},
        ]

        response = test_app.get("/api/v1/workers")
        assert response.status_code == 200
        data = response.json()
        assert data["total_workers"] == 2
        assert len(data["workers"]) == 2
        assert data["workers"][1]["active_task_count"] == 1


def test_workers_no_workers(test_app):
    """GET /api/v1/workers should handle no active workers gracefully."""
    with patch("app.services.health_service.get_active_workers") as mock_workers:
        mock_workers.return_value = []

        response = test_app.get("/api/v1/workers")
        assert response.status_code == 200
        data = response.json()
        assert data["total_workers"] == 0
        assert data["workers"] == []
