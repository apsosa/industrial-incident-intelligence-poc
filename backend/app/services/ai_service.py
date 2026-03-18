"""
app/services/ai_service.py
Generates an industrial AI diagnosis via OpenAI when an alert is triggered.

Two public functions:
  generate_diagnosis(alert_context)  – calls OpenAI, returns parsed result dict
  save_diagnosis(conn, alerta_id, diagnosis) – inserts into DIAGNOSTICOS_IA

Transaction note:
  save_diagnosis does NOT commit. The router layer owns the transaction so the
  diagnosis insert and the PROCESS_INCIDENT work share the same TX boundary.
"""

import json
import time

import oracledb
from openai import OpenAI

from app.config import get_settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


# -------------------------------------------------------
# System prompt – industrial expert persona
# -------------------------------------------------------

_SYSTEM_PROMPT = """\
Eres un ingeniero sénior de procesos de electrólisis de aluminio con más de 20 años \
de experiencia en la planta de Puerto Madryn, Argentina (Aluar).

Tu rol es analizar alertas operativas de las celdas de electrólisis y generar diagnósticos \
concisos, accionables y orientados a la seguridad para el equipo de operaciones de turno.

Responde SIEMPRE en formato JSON con exactamente estos campos:
{
  "severidad": "BAJA|MEDIA|ALTA|CRITICA",
  "causa_probable": "string – causa más probable del desvío (1-2 oraciones)",
  "acciones_recomendadas": "string – acciones concretas para el operador (máx 3 puntos)",
  "resumen": "string – resumen ejecutivo de una sola oración"
}

Sé directo, técnico y operacional. No agregues texto fuera del JSON.
"""


def _build_user_prompt(ctx: dict) -> str:
    """Build the user-facing prompt from alert/cell context."""
    return f"""\
ALERTA OPERATIVA – CELDA {ctx['celda_id']} (Serie {ctx['serie']})

Estado actual de la celda:
  - Voltaje de baño:    {ctx['voltaje_actual']} V
  - Temperatura de baño: {ctx['temperatura_banio']} °C
  - Amperaje:           {ctx['amperaje_actual']} A
  - Estado:             {ctx['estado']}

Evento registrado:
  - Log técnico:  {ctx['log_tecnico']}
  - Tipo de alerta: {ctx['tipo_alerta']}
  - Severidad asignada: {ctx['severidad']}
  - Regla disparada: {ctx['regla_disparo']}
  - Fecha detección: {ctx['fecha_deteccion']}

Genera el diagnóstico industrial para esta alerta.
"""


def generate_diagnosis(alert_context: dict) -> dict:
    """
    Call OpenAI and return a parsed diagnosis dict:
      analisis_ia         – full JSON string (stored as CLOB)
      recomendacion_corta – resumen field, truncated to 490 chars (VARCHAR2(500))
      modelo              – model name used
      latencia_ms         – round-trip latency in ms
    """
    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)

    user_prompt = _build_user_prompt(alert_context)
    logger.info(
        "Calling OpenAI model=%s for alerta_id=%s",
        settings.openai_model,
        alert_context.get("alerta_id"),
    )

    t0 = time.time()
    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,   # factual, low creativity
            max_tokens=512,
        )
    except Exception as exc:
        logger.error("OpenAI API call failed: %s", exc)
        raise

    latencia_ms = int((time.time() - t0) * 1000)
    raw_content = response.choices[0].message.content

    logger.info(
        "OpenAI responded in %dms for alerta_id=%s",
        latencia_ms,
        alert_context.get("alerta_id"),
    )

    # Parse JSON response; fall back to raw text storage if malformed
    try:
        parsed = json.loads(raw_content)
        resumen = parsed.get("resumen", raw_content)
    except json.JSONDecodeError:
        logger.warning("OpenAI response was not valid JSON – storing raw text")
        parsed = {"raw": raw_content}
        resumen = raw_content

    return {
        "analisis_ia": json.dumps(parsed, ensure_ascii=False),      # stored as CLOB
        "recomendacion_corta": str(resumen)[:490],                   # VARCHAR2(500)
        "modelo": settings.openai_model,
        "latencia_ms": latencia_ms,
    }


def save_diagnosis(
    conn: oracledb.Connection,
    alerta_id: int,
    diagnosis: dict,
) -> int:
    """
    Insert one row into DIAGNOSTICOS_IA and return the new diagnostico id.
    Does NOT commit – caller (router) owns the transaction.
    """
    sql = """
        INSERT INTO DIAGNOSTICOS_IA (
            alerta_id,
            analisis_ia,
            recomendacion_corta,
            modelo,
            latencia_ms,
            fecha_generacion
        ) VALUES (
            :alerta_id,
            :analisis_ia,
            :recomendacion_corta,
            :modelo,
            :latencia_ms,
            SYSDATE
        )
        RETURNING id INTO :new_id
    """
    with conn.cursor() as cur:
        new_id_var = cur.var(oracledb.NUMBER)
        cur.execute(sql, {
            "alerta_id": alerta_id,
            "analisis_ia": diagnosis["analisis_ia"],
            "recomendacion_corta": diagnosis["recomendacion_corta"],
            "modelo": diagnosis["modelo"],
            "latencia_ms": diagnosis["latencia_ms"],
            "new_id": new_id_var,
        })
        diagnostico_id = int(new_id_var.getvalue())

    logger.info(
        "Diagnosis saved: diagnostico_id=%s alerta_id=%s latencia_ms=%s",
        diagnostico_id, alerta_id, diagnosis["latencia_ms"],
    )
    return diagnostico_id
