"""
app/api/incidents.py
POST /simulate-incident – call PL/SQL, optionally generate AI diagnosis, then commit.
GET  /incidents        – return recent incidents with alert and AI summary.

Transaction ownership (Phase 4):
  The connection is NOT committed after PROCESS_INCIDENT alone.
  If an alert is generated, we:
    1. fetch alert context
    2. call OpenAI
    3. insert into DIAGNOSTICOS_IA
    4. commit ONCE after all of the above succeed
  If any step fails → rollback the entire transaction (log + alert + diagnosis undone).
"""

from fastapi import APIRouter, HTTPException

from app.schemas.incident import IncidentRow, SimulateRequest, SimulateResponse
from app.services.ai_service import generate_diagnosis, save_diagnosis
from app.services.incident_service import call_process_incident, fetch_alert_context
from app.services.oracle_service import get_connection
from app.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

_INCIDENTS_QUERY = """
    SELECT
        i.id              AS incidencia_id,
        i.celda_id,
        i.log_tecnico,
        i.fecha,
        a.id              AS alerta_id,
        a.tipo_alerta,
        a.severidad,
        a.estado_alerta,
        a.fecha_deteccion,
        d.recomendacion_corta
    FROM INCIDENCIAS_LOG i
    LEFT JOIN ALERTAS_OPERATIVAS a
           ON a.incidencia_id = i.id
    LEFT JOIN DIAGNOSTICOS_IA d
           ON d.alerta_id = a.id
    ORDER BY i.fecha DESC
    FETCH FIRST 20 ROWS ONLY
"""


@router.post("/simulate-incident", response_model=SimulateResponse, status_code=201)
def simulate_incident(payload: SimulateRequest):
    """
    Full flow:
      1. Call PROCESS_INCIDENT (no commit yet)
      2. If alert generated: fetch context → call OpenAI → insert DIAGNOSTICOS_IA
      3. Commit once at the end (or rollback on any failure)
    """
    try:
        conn = get_connection()
    except Exception as exc:
        logger.error("DB connection failed: %s", exc)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    ai_generated = False
    diagnostico_resumen = None

    try:
        # --- Step 1: Call PL/SQL procedure (no commit yet) ---
        result = call_process_incident(
            conn=conn,
            celda_id=payload.celda_id,
            log_tecnico=payload.log_tecnico,
            voltaje_sim=payload.voltaje_sim,
            temperatura_sim=payload.temperatura_sim,
            amperaje_sim=payload.amperaje_sim,
        )

        # --- Step 2: AI flow (only when an alert was generated) ---
        if result["alerta_generada"] and result["alerta_id"] is not None:
            logger.info(
                "Alert generated (alerta_id=%s) – triggering AI diagnosis",
                result["alerta_id"],
            )

            # 2a. Gather context for the prompt
            alert_ctx = fetch_alert_context(
                conn=conn,
                alerta_id=result["alerta_id"],
                log_tecnico=payload.log_tecnico,
            )

            # 2b. Call OpenAI (outside the cursor, no DB involvement)
            diagnosis = generate_diagnosis(alert_ctx)

            # 2c. Persist diagnosis in the same open transaction
            save_diagnosis(
                conn=conn,
                alerta_id=result["alerta_id"],
                diagnosis=diagnosis,
            )

            ai_generated = True
            diagnostico_resumen = diagnosis["recomendacion_corta"]

        # --- Step 3: Single commit for the whole flow ---
        conn.commit()
        logger.info(
            "Transaction committed – celda_id=%s alerta_generada=%s ai_generated=%s",
            payload.celda_id, result["alerta_generada"], ai_generated,
        )

    except Exception as exc:
        conn.rollback()
        logger.error(
            "Transaction rolled back for celda_id=%s – %s",
            payload.celda_id, exc,
        )
        error_msg = str(exc)
        if "ORA-20001" in error_msg:
            raise HTTPException(
                status_code=404,
                detail=f"Cell not found: {payload.celda_id}",
            ) from exc
        # Distinguish AI failures from DB failures for clearer error messages
        if "openai" in type(exc).__module__.lower() or "openai" in error_msg.lower():
            raise HTTPException(
                status_code=502,
                detail="AI diagnosis service unavailable – transaction rolled back",
            ) from exc
        raise HTTPException(
            status_code=500,
            detail="Incident processing failed",
        ) from exc
    finally:
        conn.close()

    return SimulateResponse(
        celda_id=payload.celda_id,
        incidencia_id=result["incidencia_id"],
        alerta_id=result["alerta_id"],
        alerta_generada=result["alerta_generada"],
        ai_generated=ai_generated,
        diagnostico_resumen=diagnostico_resumen,
        message=(
            "Alert generated and AI diagnosis stored"
            if ai_generated
            else "Alert generated" if result["alerta_generada"]
            else "No alert triggered"
        ),
    )


@router.get("/incidents", response_model=list[IncidentRow])
def get_incidents():
    """Return the 20 most recent incidents with alert data and AI summary (if any)."""
    try:
        conn = get_connection()
    except Exception as exc:
        logger.error("DB connection failed: %s", exc)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

    try:
        with conn.cursor() as cur:
            cur.execute(_INCIDENTS_QUERY)
            columns = [col[0].lower() for col in cur.description]
            rows = [dict(zip(columns, row)) for row in cur.fetchall()]
        return rows
    except Exception as exc:
        logger.error("GET /incidents query failed: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to fetch incidents") from exc
    finally:
        conn.close()
