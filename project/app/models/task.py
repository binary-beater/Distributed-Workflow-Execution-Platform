"""
SQLAlchemy model for the tasks table.
Stores full lifecycle metadata for every submitted task.
"""
import enum
from datetime import datetime

from sqlalchemy import Column, String, Integer, DateTime, Enum, Text
from sqlalchemy import Float

from app.db.base import Base


class TaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    RETRYING = "RETRYING"


class TaskPriority(str, enum.Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Task(Base):
    """
    Represents a single unit of work submitted to the platform.

    Columns
    -------
    id              : Auto-increment primary key (internal DB id)
    task_id         : Celery task UUID — used as the public identifier
    task_name       : Name of the registered Celery task
    status          : Current lifecycle status
    priority        : Queue priority (HIGH / MEDIUM / LOW)
    retry_count     : How many times this task has been retried
    worker_id       : Hostname of the Celery worker that processed it
    created_at      : When the task was submitted
    started_at      : When the worker picked it up
    completed_at    : When the task finished (success or failure)
    execution_time_ms: Wall-clock time in milliseconds
    error_message   : Last exception message if the task failed
    payload         : JSON-serialized input payload
    result          : JSON-serialized output result
    """

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    task_id = Column(String(255), unique=True, index=True, nullable=False)
    task_name = Column(String(255), nullable=False)
    status = Column(
        Enum(TaskStatus),
        default=TaskStatus.PENDING,
        nullable=False,
        index=True,
    )
    priority = Column(
        Enum(TaskPriority),
        default=TaskPriority.MEDIUM,
        nullable=False,
        index=True,
    )
    retry_count = Column(Integer, default=0, nullable=False)
    worker_id = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    execution_time_ms = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    payload = Column(Text, nullable=True)   # JSON string
    result = Column(Text, nullable=True)    # JSON string

    def __repr__(self) -> str:
        return (
            f"<Task id={self.id} task_id={self.task_id!r} "
            f"status={self.status} priority={self.priority}>"
        )
