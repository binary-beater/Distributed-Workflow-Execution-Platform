"""
Test configuration and shared fixtures.

Uses SQLite in-memory so tests run without Docker/PostgreSQL.
Mocks init_db and celery so no broker is needed either.
"""
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock

# ---- SQLite test engine (no PostgreSQL needed) ----
SQLITE_URL = "sqlite:///./test_workflow.db"

engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Swap the real PostgreSQL session for a SQLite test session."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Create all tables once before the session, drop them after."""
    from app.db.base import Base
    import app.models.task  # noqa: F401 — registers Task model with Base

    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    # Dispose engine connections before deleting the file (required on Windows)
    engine.dispose()
    import os
    try:
        if os.path.exists("test_workflow.db"):
            os.remove("test_workflow.db")
    except PermissionError:
        pass  # Non-critical — file will be overwritten on next run


@pytest.fixture(scope="module")
def test_app(setup_test_db):
    """
    FastAPI TestClient with:
      - DB dependency overridden to SQLite
      - init_db patched so startup doesn't hit PostgreSQL
      - celery.send_task patched to return a unique UUID per call
    """
    with patch("app.main.init_db", return_value=None), \
         patch("app.services.task_service.celery_app") as mock_celery:

        # Return a fresh UUID for every send_task call — avoids UNIQUE collisions
        def _unique_result(*args, **kwargs):
            result = MagicMock()
            result.id = str(uuid.uuid4())
            return result

        mock_celery.send_task.side_effect = _unique_result

        from app.main import app
        from app.db.session import get_db

        app.dependency_overrides[get_db] = override_get_db

        with TestClient(app, raise_server_exceptions=False) as client:
            yield client

        app.dependency_overrides.clear()
