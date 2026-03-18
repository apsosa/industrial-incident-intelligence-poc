"""
app/schemas/incident.py
Pydantic models for incident simulation and incident log endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# -------------------------------------------------------
# POST /simulate-incident
# -------------------------------------------------------

class SimulateRequest(BaseModel):
    celda_id: int
    log_tecnico: str
    voltaje_sim: Optional[float] = None
    temperatura_sim: Optional[float] = None
    amperaje_sim: Optional[int] = None


class SimulateResponse(BaseModel):
    celda_id: int
    incidencia_id: int
    alerta_id: Optional[int]
    alerta_generada: bool
    ai_generated: bool = False
    diagnostico_resumen: Optional[str] = None  # recomendacion_corta from AI
    message: str


# -------------------------------------------------------
# GET /incidents
# -------------------------------------------------------

class IncidentRow(BaseModel):
    incidencia_id: int
    celda_id: int
    log_tecnico: str
    fecha: datetime
    # Alert fields – None when no alert was generated
    alerta_id: Optional[int] = None
    tipo_alerta: Optional[str] = None
    severidad: Optional[str] = None
    estado_alerta: Optional[str] = None
    fecha_deteccion: Optional[datetime] = None
    # AI diagnosis summary – None when no diagnosis was generated
    recomendacion_corta: Optional[str] = None
