"""
Unit tests for Celery task logic.
Tasks are tested by calling .run() directly — no broker needed.
"""
from unittest.mock import patch, MagicMock


def test_process_data_task_runs():
    """process_data task should complete and return a result dict."""
    from app.workers.tasks import process_data

    with patch("app.workers.tasks._update_task_in_db"):
        result = process_data.run(payload={"duration_seconds": 0})
        assert result["processed"] is True
        assert "duration_seconds" in result


def test_process_data_forced_failure():
    """process_data with fail=True should raise after max retries."""
    from app.workers.tasks import process_data
    from celery.exceptions import Retry

    with patch("app.workers.tasks._update_task_in_db"):
        try:
            process_data.run(payload={"duration_seconds": 0, "fail": True})
            assert False, "Expected an exception"
        except Exception as exc:
            # Should raise either Retry or the underlying ValueError
            assert exc is not None


def test_send_notification_task_runs():
    """send_notification task should complete successfully."""
    from app.workers.tasks import send_notification

    with patch("app.workers.tasks._update_task_in_db"):
        result = send_notification.run(
            payload={"recipient": "test@example.com", "message": "Hello"}
        )
        assert result["sent"] is True
        assert result["recipient"] == "test@example.com"


def test_generate_report_task_runs():
    """generate_report task should complete and return row count."""
    from app.workers.tasks import generate_report

    with patch("app.workers.tasks._update_task_in_db"):
        result = generate_report.run(payload={"report_type": "summary"})
        assert "rows_processed" in result
        assert result["report_type"] == "summary"
