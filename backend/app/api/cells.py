"""
app/api/cells.py
GET /cells – return all 20 electrolysis cells from Oracle.
"""

from fastapi import APIRouter, HTTPException

from app.schemas.cell import CellResponse
from app.services.oracle_service import get_connection
from app.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

_QUERY = """
    SELECT
        id,
        serie,
        voltaje_actual,
        temperatura_banio,
        amperaje_actual,
        estado,
        updated_at
    FROM CELDAS_ELECTROLISIS
    ORDER BY id
"""


@router.get("/cells", response_model=list[CellResponse])
def get_cells():
    """Return all electrolysis cells ordered by id."""
    try:
        conn = get_connection()
    except Exception as exc:
        logger.error("DB connection failed: %s", exc)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    try:
        with conn.cursor() as cur:
            cur.execute(_QUERY)
            columns = [col[0].lower() for col in cur.description]
            rows = [dict(zip(columns, row)) for row in cur.fetchall()]
        return rows
    except Exception as exc:
        logger.error("GET /cells query failed: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to fetch cells") from exc
    finally:
        conn.close()
