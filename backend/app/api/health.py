"""
app/api/health.py
GET /health – liveness check with optional Oracle ping.
"""

from fastapi import APIRouter

from app.services.oracle_service import get_connection
from app.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health")
def health():
    """Return application status and database connectivity."""
    db_status = "ok"
    db_detail = None

    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM DUAL")
        conn.close()
    except Exception as exc:
        logger.error("Oracle health check failed: %s", exc)
        db_status = "error"
        db_detail = str(exc)

    return {
        "status": "ok",
        "database": db_status,
        **({"database_error": db_detail} if db_detail else {}),
    }
