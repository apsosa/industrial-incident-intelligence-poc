-- =======================================================
-- 02_seed.sql
-- Inserts 20 electrolysis cells with realistic sensor data.
-- All cells represent a healthy operational baseline.
-- Guarded: only runs once (idempotent).
--
-- BASELINE GUARANTEE:
--   Every cell with estado = 'Operativa' is confirmed below
--   all alert thresholds defined in PROCESS_INCIDENT:
--     Voltage     < 5.2 V        (seed max: 5.03 V)
--     Temperature < 965 °C       (seed max: 963.7 °C)
--     Amperage    145k – 158k A  (seed range: 148.5k – 154k)
--
--   Calling PROCESS_INCIDENT without simulation overrides on any
--   Operativa cell will NOT generate any alert.
--   Alerts are triggered exclusively via p_voltaje_sim /
--   p_temperatura_sim / p_amperaje_sim in Phase 3.
-- =======================================================

SET DEFINE OFF;
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER SESSION SET CURRENT_SCHEMA = SYSTEM;

DECLARE
  v_count NUMBER;
BEGIN
  SELECT COUNT(*) INTO v_count FROM CELDAS_ELECTROLISIS;
  IF v_count = 0 THEN

    -- =========================================================
    -- Serie A  (cells 1–10)  –  all values within normal range
    -- =========================================================

    -- A-1: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.82, 955.3, 152000, 'Operativa');

    -- A-2: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.90, 962.1, 150500, 'Operativa');

    -- A-3: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.75, 948.7, 153200, 'Operativa');

    -- A-4: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.88, 951.4, 149800, 'Operativa');

    -- A-5: Mantenimiento – excluded from simulations
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.95, 958.0, 151600, 'Mantenimiento');

    -- A-6: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.79, 960.5, 154000, 'Operativa');

    -- A-7: normal (5.01 V – below 5.2 threshold)
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 5.01, 945.2, 148500, 'Operativa');

    -- A-8: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.83, 952.9, 150100, 'Operativa');

    -- A-9: normal (958.8 °C – safely below threshold)
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.91, 958.8, 151800, 'Operativa');

    -- A-10: normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('A', 4.77, 949.8, 152500, 'Operativa');

    -- =========================================================
    -- Serie B  (cells 11–20)  –  all values within normal range
    -- =========================================================

    -- B-1 (id 11): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.86, 953.1, 150800, 'Operativa');

    -- B-2 (id 12): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.93, 957.4, 149200, 'Operativa');

    -- B-3 (id 13): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.80, 943.6, 153600, 'Operativa');

    -- B-4 (id 14): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.72, 961.0, 151300, 'Operativa');

    -- B-5 (id 15): normal (5.03 V – below 5.2 threshold)
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 5.03, 955.8, 150600, 'Operativa');

    -- B-6 (id 16): Mantenimiento – excluded from simulations
    --   (968.2 °C would exceed threshold if simulated – intentionally disabled)
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.89, 968.2, 152900, 'Mantenimiento');

    -- B-7 (id 17): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.78, 946.5, 149700, 'Operativa');

    -- B-8 (id 18): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.85, 954.3, 151100, 'Operativa');

    -- B-9 (id 19): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.96, 963.7, 150300, 'Operativa');

    -- B-10 (id 20): normal
    INSERT INTO CELDAS_ELECTROLISIS (serie, voltaje_actual, temperatura_banio, amperaje_actual, estado)
      VALUES ('B', 4.74, 947.9, 152200, 'Operativa');

    COMMIT;
  END IF;
END;
/
