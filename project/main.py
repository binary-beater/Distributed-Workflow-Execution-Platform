# -----------------------------------------------------------------------
# LEGACY ENTRY POINT — kept for backwards compatibility only.
# The application has been refactored into the modular app/ package.
#
# New entry point:  app/main.py
# Run with:         uvicorn app.main:app --host 0.0.0.0 --port 8000
# -----------------------------------------------------------------------
from app.main import app  # noqa: F401 — re-export for any legacy references
