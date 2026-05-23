"""
Centralized logging configuration for API and workers.
"""
import logging
import sys


def setup_logging(name: str = "app") -> logging.Logger:
    """
    Configure and return a logger with a consistent format.
    Used by both the FastAPI app and Celery workers.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Avoid adding duplicate handlers if called multiple times
        return logger

    logger.setLevel(logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


# Module-level loggers — import these directly in other modules
api_logger = setup_logging("api")
worker_logger = setup_logging("worker")
db_logger = setup_logging("db")
