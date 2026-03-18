# Implementation Plan – Phase 2 Refinement (Oracle PL/SQL only)

Refine [oracle/init/03_procedure.sql](file:///home/pato/Desktop/iii_poc/oracle/init/03_procedure.sql) and [oracle/init/02_seed.sql](file:///home/pato/Desktop/iii_poc/oracle/init/02_seed.sql). Schema ([01_schema.sql](file:///home/pato/Desktop/iii_poc/oracle/init/01_schema.sql)) is unchanged.

---

## Design Decisions

### Decision 1 – Remove COMMIT from the procedure

> [!IMPORTANT]
> The current `COMMIT` inside `PROCESS_INCIDENT` is **removed**.
>
> **Why**: `python-oracledb` manages the connection transaction. If the procedure commits internally, FastAPI loses the ability to roll back if the subsequent AI-diagnosis step fails. The caller (FastAPI) must own the commit boundary.
>
> **Trade-off**: The procedure now runs in the caller's transaction. If FastAPI crashes between the procedure call and its own `connection.commit()`, Oracle will auto-rollback on connection close — which is the correct, safe default.
>
> A comment in the SQL file documents this decision.

### Decision 2 – Add OUT parameters

Three OUT parameters are added:

| Parameter | Type | Meaning |
|---|---|---|
| `p_incidencia_id` | OUT NUMBER | ID of the inserted log row |
| `p_alerta_id` | OUT NUMBER | ID of the **first** alert created (NULL if none) |
| `p_alerta_generada` | OUT NUMBER | `1` if any alert was triggered, `0` if none |

> [!NOTE]
> Only the **first** alert ID is returned. The spec says the procedure creates alerts (plural), but FastAPI only needs one handle to retrieve all alerts for a given incidencia. Returning a collection would require Oracle nested tables and make Python integration harder. Keeping it to one ID is enough for Phase 3.

### Decision 3 – Simulation sensor overrides (IN, optional)

Three optional IN override parameters are added:

| Parameter | Default | Meaning |
|---|---|---|
| `p_voltaje_sim` | NULL | If not NULL, use this voltage instead of DB value |
| `p_temperatura_sim` | NULL | If not NULL, use this temperature instead of DB value |
| `p_amperaje_sim` | NULL | If not NULL, use this amperage instead of DB value |

**Why**: All 20 seeded cells have normal/healthy values. Without overrides, calling the procedure on any seeded cell would never generate an alert — making the demo untestable. The simulation endpoint in Phase 3 will pass anomalous values here, while the DB reflects the real (healthy) sensor state.

When overrides are provided, the procedure also **updates `CELDAS_ELECTROLISIS`** with the simulated values, so the dashboard reflects the anomaly.

---

## Threshold Calibration

Tightened to make alerts trigger reliably in demo scenarios:

| Rule | Old threshold | New threshold | Rationale |
|---|---|---|---|
| R1 Voltage | >5.5 V | >5.2 V | Cells seed at 4.72–5.03; a simulated value of 5.3 now triggers |
| R2 Temperature | >970 °C | >965 °C | Cells seed at 943–968; 966+ triggers (cell B-6 at 968.2 is borderline) |
| R3 Amperage | <140k or >160k A | <145k or >158k A | Tighter band; cells at 148.5k or 153.6k are safe, simulation at 144k or 159k triggers |

> [!NOTE]
> Seed values for cells with `estado = 'Operativa'` remain **below** all thresholds — they represent a healthy baseline. Two cells are in `Mantenimiento` and are never simulated.

---

## Files Changed

### [03_procedure.sql](file:///home/pato/Desktop/iii_poc/oracle/init/03_procedure.sql) — full rewrite of procedure signature + body

#### Changes from current version:
- `+` 3 OUT params: `p_incidencia_id`, `p_alerta_id`, `p_alerta_generada`
- `+` 3 optional IN sim params: `p_voltaje_sim`, `p_temperatura_sim`, `p_amperaje_sim`
- `-` `COMMIT` removed (documented with comment)
- `~` Thresholds tightened (R1: 5.2V, R2: 965°C, R3: 145k–158k)
- `~` `p_alerta_id` set from RETURNING on first alert insert

### [02_seed.sql](file:///home/pato/Desktop/iii_poc/oracle/init/02_seed.sql) — annotation only (no data changes)

- Adds inline comments marking which cells would trigger alerts if simulated
- No row data is changed — seed values remain the healthy baseline

---

## Verification Plan

```sql
-- Test via sqlplus inside the container:
-- Simulate a high-voltage incident on cell 1 (override: 5.4 V)
DECLARE
  v_inc_id  NUMBER;
  v_alt_id  NUMBER;
  v_flag    NUMBER;
BEGIN
  PROCESS_INCIDENT(
    p_celda_id      => 1,
    p_log_tecnico   => 'Simulacion: voltaje critico detectado',
    p_incidencia_id => v_inc_id,
    p_alerta_id     => v_alt_id,
    p_alerta_generada => v_flag,
    p_voltaje_sim   => 5.4,
    p_temperatura_sim => NULL,
    p_amperaje_sim  => NULL
  );
  COMMIT;
  DBMS_OUTPUT.PUT_LINE('Incidencia: ' || v_inc_id);
  DBMS_OUTPUT.PUT_LINE('Alerta:     ' || NVL(TO_CHAR(v_alt_id), 'ninguna'));
  DBMS_OUTPUT.PUT_LINE('Flag:       ' || v_flag);
END;
/
-- Expected: flag=1, alerta_id is set, ALERTAS_OPERATIVAS has 1 row,
--           CELDAS where id=1 has estado='Alerta', voltaje_actual=5.4
```
