"""
main.py
FastAPI application entry point.
Registers all routers.
"""

from fastapi import FastAPI

from app.api import cells, health, incidents
from app.utils.logging import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="Industrial Incident Intelligence API",
    description="POC – Aluar electrolysis cell monitoring with PL/SQL + AI diagnostics",
    version="0.3.0",
)

app.include_router(health.router, tags=["health"])
app.include_router(cells.router, tags=["cells"])
app.include_router(incidents.router, tags=["incidents"])

logger.info("III API started – Phase 3")
