# Implementation Plan – Phase 3 (FastAPI Backend)

Connect FastAPI to Oracle XE via `python-oracledb` and expose 4 endpoints.

---

## Design Decisions

### Oracle connection mode: Thin (no Oracle Client libs needed)
`python-oracledb` defaults to **thin mode** — no Oracle Instant Client required in the Docker image. This keeps the Dockerfile simple. If thick mode is ever needed (e.g. for advanced features), it can be opted into explicitly.

### DSN approach: host/port/service_name
Splitting the DSN into `ORACLE_HOST`, `ORACLE_PORT`, `ORACLE_SERVICE_NAME` (as the spec requests) instead of a single `ORACLE_DSN` string. Simpler to configure via `docker-compose` env vars.

### No connection pool for Phase 3
A simple `get_connection()` helper that opens/closes per request. Sufficient for a local POC demo. A pool can be added in a later phase without API changes.

### Synchronous handlers only
No `async def` — avoids the complexity of `oracledb.connect_async()` and keeps the code readable. FastAPI handles sync handlers via threadpool automatically.

### Transaction ownership in Python
As established in Phase 2, `PROCESS_INCIDENT` does not commit. Python calls `connection.commit()` on success and `connection.rollback()` on failure in POST `/simulate-incident`.

### GET /incidents: LEFT JOIN query
`INCIDENCIAS_LOG LEFT JOIN ALERTAS_OPERATIVAS` — returns all incidents, with alert columns as NULL when no alert was generated. Ordered by `fecha DESC`, limited to 20 rows.

---

## File Changes

### Infrastructure

#### [MODIFY] [.env.example](file:///home/pato/Desktop/iii_poc/.env.example)
Switch from `ORACLE_DSN` to `ORACLE_HOST`, `ORACLE_PORT`, `ORACLE_SERVICE_NAME`.

#### [MODIFY] [backend/Dockerfile](file:///home/pato/Desktop/iii_poc/backend/Dockerfile)
No structural changes needed — thin mode requires no Oracle Client. Only [requirements.txt](file:///home/pato/Desktop/iii_poc/backend/requirements.txt) changes affect the build.

#### [MODIFY] [backend/requirements.txt](file:///home/pato/Desktop/iii_poc/backend/requirements.txt)
Add `python-oracledb` and `python-dotenv`.

---

### Backend Application

#### [MODIFY] [backend/main.py](file:///home/pato/Desktop/iii_poc/backend/main.py)
Wire up all routers. Include lifespan startup log.

#### [NEW] [backend/app/config.py](file:///home/pato/Desktop/iii_poc/backend/app/config.py)
Reads env vars via `python-dotenv`. Exposes a `Settings` dataclass with Oracle connection fields.

#### [NEW] [backend/app/services/oracle_service.py](file:///home/pato/Desktop/iii_poc/backend/app/services/oracle_service.py)
`get_connection()` — opens a `python-oracledb` thin-mode connection using Settings. Used as a context manager pattern in endpoints.

#### [NEW] [backend/app/services/incident_service.py](file:///home/pato/Desktop/iii_poc/backend/app/services/incident_service.py)
`call_process_incident(conn, payload)` — binds IN/OUT params to `PROCESS_INCIDENT` and returns a dict with `incidencia_id`, `alerta_id`, `alerta_generada`.

#### [NEW] [backend/app/schemas/cell.py](file:///home/pato/Desktop/iii_poc/backend/app/schemas/cell.py)
`CellResponse` Pydantic model.

#### [NEW] [backend/app/schemas/incident.py](file:///home/pato/Desktop/iii_poc/backend/app/schemas/incident.py)
`SimulateRequest`, `SimulateResponse`, `IncidentRow` Pydantic models.

#### [NEW] [backend/app/api/health.py](file:///home/pato/Desktop/iii_poc/backend/app/api/health.py)
`GET /health` — returns `{"status": "ok", "database": "ok"|"error"}` with a lightweight Oracle ping.

#### [NEW] [backend/app/api/cells.py](file:///home/pato/Desktop/iii_poc/backend/app/api/cells.py)
`GET /cells` — queries `CELDAS_ELECTROLISIS` ordered by `id`, serializes with `CellResponse`.

#### [NEW] [backend/app/api/incidents.py](file:///home/pato/Desktop/iii_poc/backend/app/api/incidents.py)
- `POST /simulate-incident` — calls `incident_service.call_process_incident`, commits/rollbacks, returns `SimulateResponse`.
- `GET /incidents` — LEFT JOIN query, returns list of `IncidentRow`.

#### [NEW] [backend/app/utils/logging.py](file:///home/pato/Desktop/iii_poc/backend/app/utils/logging.py)
Simple `get_logger(name)` wrapper around stdlib `logging`. One-liner; keeps import consistent across modules.

---

## Verification Plan

```bash
# 1. Start services (Oracle must be initialized first)
cd /home/pato/Desktop/iii_poc
cp .env.example .env   # if not done already
docker-compose up -d

# 2. Health check
curl -s http://localhost:8000/health | python3 -m json.tool
# Expected: {"status": "ok", "database": "ok"}

# 3. Cells
curl -s http://localhost:8000/cells | python3 -m json.tool
# Expected: list of 20 cells

# 4. Simulate incident (no alert – cell 1 is healthy baseline)
curl -s -X POST http://localhost:8000/simulate-incident \
  -H "Content-Type: application/json" \
  -d '{"celda_id": 1, "log_tecnico": "Lectura rutinaria"}' \
  | python3 -m json.tool
# Expected: alerta_generada=0

# 5. Simulate incident WITH override (triggers alert)
curl -s -X POST http://localhost:8000/simulate-incident \
  -H "Content-Type: application/json" \
  -d '{"celda_id": 1, "log_tecnico": "Voltaje critico", "voltaje_sim": 5.4}' \
  | python3 -m json.tool
# Expected: alerta_generada=1, alerta_id is set

# 6. Get incidents
curl -s http://localhost:8000/incidents | python3 -m json.tool
# Expected: 2 rows, second one has alert fields populated
```
