"""
app/services/incident_service.py
Calls the PROCESS_INCIDENT PL/SQL procedure and returns OUT parameters.

Transaction note:
  This function does NOT commit or rollback.
  The router layer owns the transaction boundary so it can chain
  additional work (e.g., Phase 4 AI diagnosis insert) in the same TX.
"""

import oracledb

from app.utils.logging import get_logger

logger = get_logger(__name__)


def call_process_incident(
    conn: oracledb.Connection,
    celda_id: int,
    log_tecnico: str,
    voltaje_sim: float | None = None,
    temperatura_sim: float | None = None,
    amperaje_sim: int | None = None,
) -> dict:
    """
    Execute PROCESS_INCIDENT and return a dict with:
      incidencia_id   – ID of the inserted log row
      alerta_id       – ID of the first alert created (None if none)
      alerta_generada – True if at least one alert was triggered
    """
    with conn.cursor() as cur:
        # Bind OUT variables
        out_incidencia_id = cur.var(oracledb.NUMBER)
        out_alerta_id = cur.var(oracledb.NUMBER)
        out_alerta_generada = cur.var(oracledb.NUMBER)

        logger.info(
            "Calling PROCESS_INCIDENT: celda_id=%s voltaje_sim=%s temp_sim=%s amp_sim=%s",
            celda_id, voltaje_sim, temperatura_sim, amperaje_sim,
        )

        cur.callproc(
            "PROCESS_INCIDENT",
            [
                celda_id,           # p_celda_id      IN
                log_tecnico,        # p_log_tecnico    IN
                out_incidencia_id,  # p_incidencia_id  OUT
                out_alerta_id,      # p_alerta_id      OUT
                out_alerta_generada,# p_alerta_generada OUT
                voltaje_sim,        # p_voltaje_sim    IN (optional)
                temperatura_sim,    # p_temperatura_sim IN (optional)
                amperaje_sim,       # p_amperaje_sim   IN (optional)
            ],
        )

        incidencia_id = int(out_incidencia_id.getvalue())
        raw_alerta_id = out_alerta_id.getvalue()
        alerta_id = int(raw_alerta_id) if raw_alerta_id is not None else None
        alerta_generada = int(out_alerta_generada.getvalue() or 0) == 1

        logger.info(
            "PROCESS_INCIDENT result: incidencia_id=%s alerta_id=%s alerta_generada=%s",
            incidencia_id, alerta_id, alerta_generada,
        )

        return {
            "incidencia_id": incidencia_id,
            "alerta_id": alerta_id,
            "alerta_generada": alerta_generada,
        }


def fetch_alert_context(
    conn: oracledb.Connection,
    alerta_id: int,
    log_tecnico: str,
) -> dict:
    """
    Fetch cell and alert fields needed to build the AI prompt.
    Returns a flat dict consumed by ai_service.generate_diagnosis().
    """
    sql = """
        SELECT
            c.id               AS celda_id,
            c.serie,
            c.voltaje_actual,
            c.temperatura_banio,
            c.amperaje_actual,
            c.estado,
            a.tipo_alerta,
            a.severidad,
            a.regla_disparo,
            a.fecha_deteccion
        FROM ALERTAS_OPERATIVAS a
        JOIN CELDAS_ELECTROLISIS c ON c.id = a.celda_id
        WHERE a.id = :alerta_id
    """
    with conn.cursor() as cur:
        cur.execute(sql, {"alerta_id": alerta_id})
        columns = [col[0].lower() for col in cur.description]
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"alerta_id {alerta_id} not found when building AI context")
        ctx = dict(zip(columns, row))

    # Include the free-text log (not stored on the alert row itself)
    ctx["alerta_id"] = alerta_id
    ctx["log_tecnico"] = log_tecnico
    return ctx
