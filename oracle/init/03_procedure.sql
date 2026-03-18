-- =======================================================
-- 03_procedure.sql
-- Core PL/SQL procedure: PROCESS_INCIDENT
--
-- Responsibilities:
--   1. Insert a technical log entry
--   2. Read sensor values (from DB, or from simulation overrides)
--   3. Optionally write simulated sensor values back to the cell
--   4. Evaluate anomaly rules (voltage, temperature, amperage)
--   5. Create operational alerts for each rule triggered
--   6. Update cell status to 'Alerta' if any rule fired
--
-- Transaction note:
--   This procedure does NOT issue COMMIT or ROLLBACK.
--   The caller (FastAPI / python-oracledb) owns the transaction boundary.
--   This allows the caller to:
--     - chain additional work (e.g. insert AI diagnostics) in the same TX
--     - roll back the entire unit on any downstream failure
--   The connection's auto-rollback on close is the safety net if the
--   caller crashes before committing.
--
-- Parameters:
--   IN  p_celda_id        – ID of the cell being simulated
--   IN  p_log_tecnico     – Free-text technical description of the incident
--   OUT p_incidencia_id   – ID of the INCIDENCIAS_LOG row just inserted
--   OUT p_alerta_id       – ID of the FIRST alert created (NULL if none)
--   OUT p_alerta_generada – 1 if at least one alert was triggered, 0 if none
--
--   IN  p_voltaje_sim     – Optional: override voltage reading (simulation)
--   IN  p_temperatura_sim – Optional: override temperature reading (simulation)
--   IN  p_amperaje_sim    – Optional: override amperage reading (simulation)
--
--   When sim overrides are provided, the procedure also writes them back
--   to CELDAS_ELECTROLISIS so the dashboard reflects the anomaly.
-- =======================================================
SET DEFINE OFF;
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER SESSION SET CURRENT_SCHEMA = SYSTEM;

CREATE OR REPLACE PROCEDURE PROCESS_INCIDENT (
  -- Inputs
  p_celda_id        IN  NUMBER,
  p_log_tecnico     IN  VARCHAR2,
  -- Outputs
  p_incidencia_id   OUT NUMBER,
  p_alerta_id       OUT NUMBER,
  p_alerta_generada OUT NUMBER,
  -- Optional simulation overrides (NULL = use real DB values)
  p_voltaje_sim     IN  NUMBER   DEFAULT NULL,
  p_temperatura_sim IN  NUMBER   DEFAULT NULL,
  p_amperaje_sim    IN  NUMBER   DEFAULT NULL
)
AS
  -- Effective sensor values (real or overridden)
  v_voltaje     NUMBER(5,2);
  v_temperatura NUMBER(6,2);
  v_amperaje    NUMBER(10);

  -- Internal working variables
  v_first_alerta_id NUMBER := NULL;
  v_alert_count     NUMBER := 0;

BEGIN

  -- ---------------------------------------------------
  -- Step 1: Insert technical log, capture generated ID
  -- ---------------------------------------------------
  INSERT INTO INCIDENCIAS_LOG (celda_id, log_tecnico, fecha)
    VALUES (p_celda_id, p_log_tecnico, SYSDATE)
    RETURNING id INTO p_incidencia_id;

  -- ---------------------------------------------------
  -- Step 2: Resolve sensor values
  --   Use sim overrides when provided; otherwise read DB.
  -- ---------------------------------------------------
  SELECT
    NVL(p_voltaje_sim,     voltaje_actual),
    NVL(p_temperatura_sim, temperatura_banio),
    NVL(p_amperaje_sim,    amperaje_actual)
  INTO v_voltaje, v_temperatura, v_amperaje
  FROM CELDAS_ELECTROLISIS
  WHERE id = p_celda_id;

  -- ---------------------------------------------------
  -- Step 3: Write simulated values back to cell row
  --   Only updates the columns that were actually overridden,
  --   so the dashboard shows the anomalous reading.
  -- ---------------------------------------------------
  IF p_voltaje_sim IS NOT NULL OR p_temperatura_sim IS NOT NULL OR p_amperaje_sim IS NOT NULL THEN
    UPDATE CELDAS_ELECTROLISIS
       SET voltaje_actual    = NVL(p_voltaje_sim,     voltaje_actual),
           temperatura_banio = NVL(p_temperatura_sim, temperatura_banio),
           amperaje_actual   = NVL(p_amperaje_sim,    amperaje_actual),
           updated_at        = SYSDATE
     WHERE id = p_celda_id;
  END IF;

  -- ---------------------------------------------------
  -- Step 4 & 5: Evaluate rules → insert alerts
  --
  -- Thresholds (calibrated for demo testability):
  --   R1  Voltage     > 5.2 V          (seed max: 5.03 V → ok baseline)
  --   R2  Temperature > 965 °C         (seed max: 968.2 °C → borderline ← intentional)
  --   R3  Amperage    < 145k or > 158k (seed range: 148.5k–154k → ok baseline)
  -- ---------------------------------------------------

  -- Rule R1: High voltage
  IF v_voltaje > 5.2 THEN
    INSERT INTO ALERTAS_OPERATIVAS (
      celda_id, incidencia_id, tipo_alerta, severidad,
      regla_disparo, estado_alerta, fecha_deteccion
    ) VALUES (
      p_celda_id, p_incidencia_id,
      'VOLTAJE_ALTO', 'ALTA',
      'voltaje_actual > 5.2 V  (efectivo: ' || TO_CHAR(v_voltaje, 'FM9.99') || ' V)',
      'PENDIENTE', SYSDATE
    ) RETURNING id INTO v_first_alerta_id;
    v_alert_count := v_alert_count + 1;
  END IF;

  -- Rule R2: High bath temperature
  IF v_temperatura > 965 THEN
    DECLARE
      v_tmp_id NUMBER;
    BEGIN
      INSERT INTO ALERTAS_OPERATIVAS (
        celda_id, incidencia_id, tipo_alerta, severidad,
        regla_disparo, estado_alerta, fecha_deteccion
      ) VALUES (
        p_celda_id, p_incidencia_id,
        'TEMPERATURA_ALTA', 'ALTA',
        'temperatura_banio > 965 °C  (efectiva: ' || TO_CHAR(v_temperatura, 'FM999.9') || ' °C)',
        'PENDIENTE', SYSDATE
      ) RETURNING id INTO v_tmp_id;
      -- Only capture alerta_id for the first alert created
      IF v_alert_count = 0 THEN
        v_first_alerta_id := v_tmp_id;
      END IF;
      v_alert_count := v_alert_count + 1;
    END;
  END IF;

  -- Rule R3: Abnormal amperage
  IF v_amperaje < 145000 OR v_amperaje > 158000 THEN
    DECLARE
      v_tmp_id NUMBER;
    BEGIN
      INSERT INTO ALERTAS_OPERATIVAS (
        celda_id, incidencia_id, tipo_alerta, severidad,
        regla_disparo, estado_alerta, fecha_deteccion
      ) VALUES (
        p_celda_id, p_incidencia_id,
        'AMPERAJE_ANORMAL', 'MEDIA',
        'amperaje fuera de rango [145000-158000 A]  (efectivo: ' || TO_CHAR(v_amperaje) || ' A)',
        'PENDIENTE', SYSDATE
      ) RETURNING id INTO v_tmp_id;
      IF v_alert_count = 0 THEN
        v_first_alerta_id := v_tmp_id;
      END IF;
      v_alert_count := v_alert_count + 1;
    END;
  END IF;

  -- ---------------------------------------------------
  -- Step 6: Update cell status if any alert was generated
  -- ---------------------------------------------------
  IF v_alert_count > 0 THEN
    UPDATE CELDAS_ELECTROLISIS
       SET estado     = 'Alerta',
           updated_at = SYSDATE
     WHERE id = p_celda_id;
  END IF;

  -- ---------------------------------------------------
  -- Set OUT parameters
  -- ---------------------------------------------------
  p_alerta_id       := v_first_alerta_id;
  p_alerta_generada := CASE WHEN v_alert_count > 0 THEN 1 ELSE 0 END;

  -- NO COMMIT – the caller owns the transaction boundary.

EXCEPTION
  WHEN NO_DATA_FOUND THEN
    -- Do not rollback here; let the caller decide.
    RAISE_APPLICATION_ERROR(-20001,
      'PROCESS_INCIDENT: celda_id ' || p_celda_id || ' no existe.');
  WHEN OTHERS THEN
    RAISE;
END PROCESS_INCIDENT;
/
