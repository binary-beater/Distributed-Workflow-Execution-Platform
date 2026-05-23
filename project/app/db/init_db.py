"""
Database initialization — creates all tables on startup.
Called once when the FastAPI application starts.
"""
from app.db.base import Base
from app.db.session import engine
from app.core.logging_config import db_logger

# Import models so SQLAlchemy registers them before create_all()
import app.models.task  # noqa: F401


def init_db() -> None:
    """Create all tables if they do not already exist."""
    db_logger.info("Initializing database — creating tables if needed...")
    Base.metadata.create_all(bind=engine)
    db_logger.info("Database initialization complete.")
