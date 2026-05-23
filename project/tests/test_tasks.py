"""
Tests for the task submission and status API endpoints.
"""
import json
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Task submission
# ---------------------------------------------------------------------------

def test_submit_task_success(test_app):
    """POST /api/v1/tasks should return 201 with a task_id."""
    response = test_app.post(
        "/api/v1/tasks",
        json={"task_name": "process_data", "priority": "HIGH"},
    )
    assert response.status_code == 201
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "PENDING"
    assert data["priority"] == "HIGH"


def test_submit_task_with_payload(test_app):
    """POST /api/v1/tasks should accept an optional payload."""
    response = test_app.post(
        "/api/v1/tasks",
        json={
            "task_name": "process_data",
            "payload": {"duration_seconds": 2},
            "priority": "MEDIUM",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "PENDING"


def test_submit_task_invalid_name(test_app):
    """POST /api/v1/tasks with an unknown task_name should return 422."""
    response = test_app.post(
        "/api/v1/tasks",
        json={"task_name": "nonexistent_task"},
    )
    assert response.status_code == 422


def test_submit_task_missing_name(test_app):
    """POST /api/v1/tasks without task_name should return 422."""
    response = test_app.post("/api/v1/tasks", json={})
    assert response.status_code == 422


def test_submit_task_invalid_priority(test_app):
    """POST /api/v1/tasks with an invalid priority should return 422."""
    response = test_app.post(
        "/api/v1/tasks",
        json={"task_name": "process_data", "priority": "ULTRA"},
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Task status
# ---------------------------------------------------------------------------

def test_get_task_status(test_app):
    """GET /api/v1/tasks/{task_id} should return task metadata."""
    # Submit first
    submit_resp = test_app.post(
        "/api/v1/tasks",
        json={"task_name": "send_notification", "priority": "LOW"},
    )
    assert submit_resp.status_code == 201
    task_id = submit_resp.json()["task_id"]

    # Then fetch status
    status_resp = test_app.get(f"/api/v1/tasks/{task_id}")
    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["task_id"] == task_id
    assert data["status"] == "PENDING"
    assert data["task_name"] == "send_notification"
    assert data["priority"] == "LOW"
    assert data["retry_count"] == 0


def test_get_task_not_found(test_app):
    """GET /api/v1/tasks/{task_id} for unknown id should return 404."""
    response = test_app.get("/api/v1/tasks/does-not-exist")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Task listing
# ---------------------------------------------------------------------------

def test_list_tasks(test_app):
    """GET /api/v1/tasks should return a list with total count."""
    response = test_app.get("/api/v1/tasks")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "tasks" in data
    assert isinstance(data["tasks"], list)


def test_list_tasks_filter_by_status(test_app):
    """GET /api/v1/tasks?status=PENDING should filter correctly."""
    response = test_app.get("/api/v1/tasks?status=PENDING")
    assert response.status_code == 200
    data = response.json()
    for task in data["tasks"]:
        assert task["status"] == "PENDING"


def test_list_tasks_filter_by_priority(test_app):
    """GET /api/v1/tasks?priority=HIGH should filter correctly."""
    response = test_app.get("/api/v1/tasks?priority=HIGH")
    assert response.status_code == 200
    data = response.json()
    for task in data["tasks"]:
        assert task["priority"] == "HIGH"


def test_list_tasks_pagination(test_app):
    """GET /api/v1/tasks?limit=1&offset=0 should respect pagination."""
    response = test_app.get("/api/v1/tasks?limit=1&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data["tasks"]) <= 1


# ---------------------------------------------------------------------------
# Root endpoint
# ---------------------------------------------------------------------------

def test_root(test_app):
    """GET / should return platform info."""
    response = test_app.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "docs" in data
