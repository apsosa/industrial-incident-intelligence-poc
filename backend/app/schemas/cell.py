"""
app/schemas/cell.py
Pydantic model for CELDAS_ELECTROLISIS rows.
"""

from datetime import datetime

from pydantic import BaseModel


class CellResponse(BaseModel):
    id: int
    serie: str
    voltaje_actual: float
    temperatura_banio: float
    amperaje_actual: int
    estado: str
    updated_at: datetime

    model_config = {"from_attributes": True}
