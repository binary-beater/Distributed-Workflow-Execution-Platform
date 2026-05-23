"""
FastAPI application entry point.

Initializes the app, registers routers, attaches middleware,
and runs DB initialization on startup.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.tasks import router as tasks_router
from app.api.monitoring import router as monitoring_router
from app.core.config import settings
from app.core.logging_config import api_logger
from app.db.init_db import init_db
from app.utils.exceptions import register_exception_handlers


# ---------------------------------------------------------------------------
# Lifespan — replaces deprecated @app.on_event("startup/shutdown")
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    api_logger.info("=== %s v%s starting up ===", settings.APP_NAME, settings.APP_VERSION)
    init_db()
    api_logger.info("All systems ready. Docs available at /docs")
    yield
    # Shutdown
    api_logger.info("=== %s shutting down ===", settings.APP_NAME)


# ---------------------------------------------------------------------------
# Create FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A production-style distributed workflow execution platform. "
        "Submit tasks, track their lifecycle, and monitor workers — all via REST."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — allow all origins in development; tighten in production
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register custom exception handlers
# ---------------------------------------------------------------------------
register_exception_handlers(app)

# ---------------------------------------------------------------------------
# Register API routers under /api/v1
# ---------------------------------------------------------------------------
API_PREFIX = "/api/v1"

app.include_router(tasks_router, prefix=API_PREFIX)
app.include_router(monitoring_router, prefix=API_PREFIX)


# ---------------------------------------------------------------------------
# Root endpoint
# ---------------------------------------------------------------------------

@app.get("/", tags=["Root"], summary="Platform info")
def root() -> dict:
    """Returns basic platform information and links to documentation."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/v1/health",
        "tasks": "/api/v1/tasks",
        "workers": "/api/v1/workers",
    }
