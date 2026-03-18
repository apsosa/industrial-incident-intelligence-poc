# Architecture – Industrial Incident Intelligence POC

## Overview

The system uses a hybrid architecture where database procedural logic and AI are coordinated by a lightweight API layer.

```
[Streamlit]
    │
    │  HTTP (REST)
    ▼
[FastAPI backend]
    │                    │
    │  python-oracledb   │  OpenAI Python SDK
    ▼                    ▼
[Oracle XE]          [OpenAI API]
[PL/SQL]
```

---

## Components

### Oracle XE + PL/SQL

**Role:** source of truth and business logic engine.

Responsibilities:
- Store electrolysis cell state (`CELDAS_ELECTROLISIS`)
- Record incident logs (`INCIDENCIAS_LOG`)
- Evaluate anomaly rules and generate alerts (`ALERTAS_OPERATIVAS`)
- Update cell operational status on alert

The core logic lives in a single PL/SQL stored procedure: `PROCESS_INCIDENT`.

**Anomaly rules evaluated by PROCESS_INCIDENT:**
- Voltage above threshold
- Temperature above threshold
- Amperage outside normal range

PL/SQL handles the INSERT / SELECT / UPDATE sequence inside the database. It does not commit — the commit is owned by FastAPI after the full flow succeeds.

### FastAPI (Python)

**Role:** orchestration layer between the database, AI, and the frontend.

Responsibilities:
- Expose a REST API consumed by Streamlit
- Call `PROCESS_INCIDENT` via `python-oracledb`
- If an alert is generated: fetch context, call OpenAI, persist the diagnosis
- Control the transaction: single commit on success, full rollback on any failure
- Serve cell and incident data to the frontend

The backend does not contain anomaly detection logic. That belongs to PL/SQL.

**Endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness check |
| `GET` | `/cells` | All 20 cells with current readings and status |
| `POST` | `/simulate-incident` | Trigger full incident flow |
| `GET` | `/incidents` | Recent incidents with alert and AI summary |

### OpenAI API

**Role:** AI diagnostic generation for confirmed alerts.

When `PROCESS_INCIDENT` generates an alert, FastAPI:
1. Fetches alert context from Oracle (cell readings, alert type, log)
2. Builds a structured prompt describing the industrial situation
3. Calls OpenAI to generate a concise diagnosis and short recommendation
4. Persists the result in `DIAGNOSTICOS_IA`

The AI acts as a senior process engineer. Output is operational and concise, not generic.

### Streamlit

**Role:** demo dashboard and simulation interface.

Responsibilities:
- Display live cell status (Operativa / Mantenimiento / Alerta)
- Show KPI counts
- Provide a simulation form to trigger the incident flow
- Display simulation results including AI diagnosis
- Show recent incidents table

Streamlit calls FastAPI. It never accesses Oracle or OpenAI directly.

---

## Data Model

```
CELDAS_ELECTROLISIS          INCIDENCIAS_LOG
  id (PK)                      id (PK)
  serie                        celda_id → CELDAS_ELECTROLISIS
  voltaje_actual               log_tecnico
  temperatura_banio            fecha
  amperaje_actual
  estado                     ALERTAS_OPERATIVAS
  updated_at                   id (PK)
                               celda_id → CELDAS_ELECTROLISIS
                               incidencia_id → INCIDENCIAS_LOG
                               tipo_alerta
                               severidad
                               regla_disparo
                               estado_alerta
                               fecha_deteccion

                             DIAGNOSTICOS_IA
                               id (PK)
                               alerta_id → ALERTAS_OPERATIVAS
                               analisis_ia
                               recomendacion_corta
                               modelo
                               latencia_ms
                               fecha_generacion
```

---

## Transaction Flow

The transaction design ensures all-or-nothing consistency across the database and external AI call:

```
1. Open Oracle connection (autocommit OFF)
2. Call PROCESS_INCIDENT via PL/SQL
   → INSERT into INCIDENCIAS_LOG
   → Evaluate anomaly rules
   → If rule fires: INSERT into ALERTAS_OPERATIVAS, UPDATE CELDAS_ELECTROLISIS.estado
   (no commit yet)
3. If alert generated:
   a. Fetch alert context (cell values, alert type, log text)
   b. Call OpenAI – generate diagnosis
   c. INSERT into DIAGNOSTICOS_IA
4. conn.commit()   ← single commit for the entire flow
5. On any failure → conn.rollback()
   All DB writes are undone. Cell state is not changed.
```

This means: if OpenAI is unavailable, or the DB insert of the diagnosis fails, the entire incident is rolled back — no partial data is committed.

---

## Docker Compose Services

| Service | Image | Exposed Port |
|---------|-------|-------------|
| `oracle` | `gvenzl/oracle-xe:21-slim` | 1521 |
| `backend` | Custom (Python 3.11) | 8000 |
| `frontend` | Custom (Python 3.11) | 8501 |

The backend waits for Oracle to pass its health check before starting. The frontend depends on the backend service.
