# Distributed Workflow Execution Platform

![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![Celery](https://img.shields.io/badge/Celery-5.3-37814A?logo=celery)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)
![Tests](https://img.shields.io/badge/Tests-20%20passed-brightgreen)

A production-style **distributed task processing platform** built with FastAPI, Celery, PostgreSQL, Redis, and Docker.

Designed as a backend engineering portfolio project demonstrating:
- Asynchronous task execution with full lifecycle tracking
- Distributed worker architecture with horizontal scaling
- Priority queue routing (HIGH / MEDIUM / LOW)
- Automatic retry with exponential backoff
- Real-time worker monitoring via REST API and Flower dashboard

---

## Architecture

```
Client (HTTP)
      │
      ▼
┌──────────────────────┐
│   FastAPI  API Layer  │   /api/v1/tasks    — submit & track tasks
│   (port 8000)         │   /api/v1/health   — system health check
│                       │   /api/v1/workers  — active worker info
└─────────┬────────────┘
          │  enqueue task (non-blocking)
          ▼
┌──────────────────────┐
│   Redis  Broker       │   3 priority queues: high · medium · low
│   (port 6379)         │   Also stores Celery task results
└─────────┬────────────┘
          │  consume task
          ▼
┌──────────────────────┐
│   Celery  Workers     │   Stateless — scale with --scale worker=N
│   (N replicas)        │   Retry up to 3× with exponential backoff
└─────────┬────────────┘
          │  persist metadata
          ▼
┌──────────────────────┐
│   PostgreSQL          │   Full task lifecycle: status, timestamps,
│   (port 5432)         │   worker_id, retry_count, error_message
└──────────────────────┘
```

---

## Features

| Feature | Details |
|---|---|
| **Async task processing** | API returns `task_id` in milliseconds; workers process in background |
| **Priority queues** | HIGH / MEDIUM / LOW — workers drain high-priority queue first |
| **Retry with backoff** | Auto-retry up to 3× with delays of 5s → 10s → 20s |
| **Task persistence** | Full lifecycle stored in PostgreSQL (status, timestamps, worker id, errors) |
| **Worker monitoring** | `GET /api/v1/workers` shows active workers and their running tasks |
| **Health checks** | `GET /api/v1/health` checks Redis, PostgreSQL, and worker count |
| **Horizontal scaling** | `docker compose up --scale worker=N` — no config changes needed |
| **Swagger UI** | Interactive API docs auto-generated at `/docs` |
| **Flower dashboard** | Real-time Celery task monitor at `http://localhost:5555` |
| **Structured logging** | Consistent log format across API, workers, and DB layer |

---

## Project Structure

```
.
├── .env.example                  # Environment variable template
├── docker-compose.yml            # All services: api, worker, redis, postgres, flower
├── README.md
└── project/
    ├── Dockerfile
    ├── requirements.txt
    ├── pytest.ini
    ├── app/
    │   ├── main.py               # FastAPI app — lifespan, routers, middleware
    │   ├── api/
    │   │   ├── tasks.py          # POST /tasks, GET /tasks, GET /tasks/{id}
    │   │   └── monitoring.py     # GET /health, GET /workers
    │   ├── workers/
    │   │   ├── celery_app.py     # Celery config — broker, queues, retry defaults
    │   │   └── tasks.py          # Task definitions: process_data, send_notification, generate_report
    │   ├── services/
    │   │   ├── task_service.py   # Enqueue + persist task, list/filter tasks
    │   │   └── health_service.py # Redis/PostgreSQL/worker health checks
    │   ├── db/
    │   │   ├── base.py           # SQLAlchemy DeclarativeBase
    │   │   ├── session.py        # Engine, session factory, get_db dependency
    │   │   └── init_db.py        # create_all() on startup
    │   ├── models/
    │   │   └── task.py           # Task ORM model + TaskStatus/TaskPriority enums
    │   ├── schemas/
    │   │   ├── task.py           # Pydantic request/response schemas
    │   │   └── health.py         # Health/worker response schemas
    │   ├── core/
    │   │   ├── config.py         # Centralized settings (all from env vars)
    │   │   └── logging_config.py # Structured logging setup
    │   └── utils/
    │       └── exceptions.py     # Global exception handlers (422, 500)
    ├── tests/
    │   ├── conftest.py           # SQLite fixtures, mocked Celery + init_db
    │   ├── test_tasks.py         # API endpoint tests
    │   ├── test_monitoring.py    # Health + worker endpoint tests
    │   └── test_worker_tasks.py  # Celery task unit tests
    └── logs/
        └── .gitkeep
```

---

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/) (v2+)

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/distributed-workflow-platform.git
cd distributed-workflow-platform
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env if you want to change ports or credentials
```

### 3. Start all services

```bash
docker compose up --build
```

This starts five services:

| Service | URL | Description |
|---|---|---|
| FastAPI | http://localhost:8000 | REST API + Swagger UI |
| Swagger UI | http://localhost:8000/docs | Interactive API docs |
| Flower | http://localhost:5555 | Celery task monitor |
| PostgreSQL | localhost:5432 | Task metadata store |
| Redis | localhost:6379 | Message broker |

### 4. Verify everything is running

```bash
curl http://localhost:8000/api/v1/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "components": {
    "redis": { "status": "ok" },
    "postgres": { "status": "ok" }
  },
  "worker_count": 1
}
```

---

## API Reference

### Submit a Task

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_name": "process_data",
    "payload": { "duration_seconds": 5 },
    "priority": "HIGH"
  }'
```

**Response `201`:**
```json
{
  "task_id": "3f7a1b2c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
  "status": "PENDING",
  "priority": "HIGH",
  "message": "Task enqueued successfully"
}
```

Available `task_name` values: `process_data` · `send_notification` · `generate_report`

Available `priority` values: `HIGH` · `MEDIUM` · `LOW`

---

### Check Task Status

```bash
curl http://localhost:8000/api/v1/tasks/3f7a1b2c-4d5e-6f7a-8b9c-0d1e2f3a4b5c
```

**Response `200`:**
```json
{
  "task_id": "3f7a1b2c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
  "task_name": "process_data",
  "status": "SUCCESS",
  "priority": "HIGH",
  "retry_count": 0,
  "worker_id": "celery@worker-1",
  "created_at": "2024-01-15T10:00:00",
  "started_at": "2024-01-15T10:00:01",
  "completed_at": "2024-01-15T10:00:06",
  "execution_time_ms": 5012.3,
  "error_message": null,
  "result": "{\"processed\": true, \"duration_seconds\": 5}"
}
```

Task lifecycle: `PENDING` → `RUNNING` → `SUCCESS` | `FAILED` | `RETRYING`

---

### List Tasks

```bash
# All tasks (paginated)
curl "http://localhost:8000/api/v1/tasks"

# Filter by status
curl "http://localhost:8000/api/v1/tasks?status=FAILED"

# Filter by priority with pagination
curl "http://localhost:8000/api/v1/tasks?priority=HIGH&limit=10&offset=0"
```

---

### Health Check

```bash
curl http://localhost:8000/api/v1/health
```

---

### Worker Status

```bash
curl http://localhost:8000/api/v1/workers
```

```json
{
  "total_workers": 2,
  "workers": [
    {
      "worker_id": "celery@worker-1",
      "status": "active",
      "active_tasks": [],
      "active_task_count": 0
    }
  ]
}
```

---

## Testing Retry Logic

Force a task to fail and watch it retry automatically:

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"task_name": "process_data", "payload": {"fail": true}, "priority": "HIGH"}'
```

Poll the returned `task_id` — you'll see the status transition:
`PENDING` → `RUNNING` → `RETRYING` → `RETRYING` → `RETRYING` → `FAILED`

Worker logs show the exponential backoff delays (5s, 10s, 20s).

---

## Scaling Workers

```bash
# Run 3 parallel workers
docker compose up --scale worker=3

# Run 5 workers
docker compose up --scale worker=5
```

Each worker instance independently consumes from all three queues in priority order. Throughput scales linearly with worker count.

---

## Running Tests

Tests use SQLite in-memory and mock Celery — no Docker required.

```bash
# From the project/ directory
cd project
pytest tests/ -v
```

Expected output:
```
20 passed in ~12s
```

Or run inside Docker:
```bash
docker compose run --rm api pytest tests/ -v
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://...@postgres:5432/workflow_db` | PostgreSQL connection string |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `CELERY_BROKER_URL` | `redis://redis:6379/0` | Celery broker |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/0` | Celery result store |
| `MAX_RETRIES` | `3` | Max task retry attempts |
| `WORKER_CONCURRENCY` | `4` | Threads per worker process |
| `API_PORT` | `8000` | FastAPI exposed port |
| `FLOWER_PORT` | `5555` | Flower dashboard port |

---

## Scalability Design

**Horizontal worker scaling** — Workers are stateless processes that pull from Redis queues. Adding more workers (`--scale worker=N`) increases throughput linearly with zero configuration changes.

**Priority queue distribution** — Three separate Redis queues (`high`, `medium`, `low`) ensure high-priority tasks are never blocked by a backlog of low-priority work. Workers always drain the high queue first.

**Non-blocking API** — The FastAPI layer never waits for task completion. It enqueues the task and returns a `task_id` in milliseconds. Clients poll for status independently, keeping the API fully responsive under load.

**Retry with exponential backoff** — Failed tasks retry up to 3 times with delays of 5s, 10s, and 20s. This handles transient failures (network blips, temporary service outages) without hammering downstream systems.

**DB connection pooling** — SQLAlchemy uses a connection pool (`pool_size=10`, `max_overflow=20`) so concurrent requests share connections efficiently without exhausting PostgreSQL.

---

## Tech Stack

| Layer | Technology |
|---|---|
| API framework | FastAPI 0.111 |
| Task queue | Celery 5.3 |
| Message broker | Redis 7 |
| Database | PostgreSQL 15 |
| ORM | SQLAlchemy 2.0 |
| Validation | Pydantic v2 |
| Containerization | Docker + Docker Compose |
| Monitoring | Flower |
| Testing | pytest + SQLite (no Docker needed) |

---

## License

MIT
