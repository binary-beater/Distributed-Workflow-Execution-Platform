"""
SQLAlchemy engine and session factory.
Provides a reusable DB session via dependency injection.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.core.config import settings
from app.core.logging_config import db_logger

# Create the SQLAlchemy engine
# pool_pre_ping=True ensures stale connections are recycled automatically
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Session factory — each request gets its own session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a DB session and ensures it is closed
    after the request completes, even if an exception is raised.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as exc:
        db_logger.error("DB session error, rolling back: %s", exc)
        db.rollback()
        raise
    finally:
        db.close()
