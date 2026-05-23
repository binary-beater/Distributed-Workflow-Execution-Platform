"""
Central configuration — all settings loaded from environment variables.
"""
import os
from functools import lru_cache


class Settings:
    # Application
    APP_NAME: str = os.getenv("APP_NAME", "Distributed Workflow Execution Platform")
    APP_VERSION: str = os.getenv("APP_VERSION", "1.0.0")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://workflow_user:workflow_pass@postgres:5432/workflow_db",
    )

    # Redis / Celery
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
    CELERY_RESULT_BACKEND: str = os.getenv(
        "CELERY_RESULT_BACKEND", "redis://redis:6379/0"
    )

    # Queue names
    HIGH_PRIORITY_QUEUE: str = "high"
    MEDIUM_PRIORITY_QUEUE: str = "medium"
    LOW_PRIORITY_QUEUE: str = "low"

    # Retry settings
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_BACKOFF: bool = True

    # Worker
    WORKER_CONCURRENCY: int = int(os.getenv("WORKER_CONCURRENCY", "4"))


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
