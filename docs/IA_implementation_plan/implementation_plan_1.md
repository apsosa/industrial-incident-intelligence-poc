# Implementation Plan – III POC Phase 1 & 2

Scaffold the project from scratch, covering Phase 1 (Docker + structure) and Phase 2 (Oracle schema, seed, PL/SQL procedure). No backend or frontend application code yet.

---

## Proposed Changes

### Root Structure

#### [NEW] [docker-compose.yml](file:///home/pato/Desktop/iii_poc/docker-compose.yml)

Three services:
- **oracle** – `gvenzl/oracle-xe:21-slim` image. Mounts `oracle/init/` to `/docker-entrypoint-initdb.d/` for auto-initialization. Exposes port `1521`. Uses `.env` vars for `ORACLE_PASSWORD`.
- **backend** – Builds from `backend/Dockerfile`. Depends on oracle. Exposes port `8000`. (Empty app for now.)
- **frontend** – Builds from `frontend/Dockerfile`. Depends on backend. Exposes port `8501`. (Empty app for now.)

#### [NEW] [.env.example](file:///home/pato/Desktop/iii_poc/.env.example)

```
ORACLE_PASSWORD=oracle
ORACLE_USER=system
ORACLE_DSN=oracle:1521/XEPDB1
OPENAI_API_KEY=sk-...
```

#### [NEW] [.gitignore](file:///home/pato/Desktop/iii_poc/.gitignore)

Standard Python + Node + Oracle + Docker ignores.

---

### Backend Scaffold

#### [NEW] [backend/Dockerfile](file:///home/pato/Desktop/iii_poc/backend/Dockerfile)

`python:3.11-slim` base. Installs `fastapi`, `uvicorn`. `CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]`. Empty `main.py` with a `/health` stub.

#### [NEW] [backend/main.py](file:///home/pato/Desktop/iii_poc/backend/main.py)

Minimal FastAPI app with `GET /health` returning `{"status": "ok"}`. No Oracle connection yet.

#### [NEW] [backend/requirements.txt](file:///home/pato/Desktop/iii_poc/backend/requirements.txt)

`fastapi`, `uvicorn[standard]`.

---

### Frontend Scaffold

#### [NEW] [frontend/Dockerfile](file:///home/pato/Desktop/iii_poc/frontend/Dockerfile)

`python:3.11-slim` base. Installs `streamlit`. `CMD ["streamlit", "run", "app.py", "--server.port=8501"]`. Empty `app.py`.

#### [NEW] [frontend/app.py](file:///home/pato/Desktop/iii_poc/frontend/app.py)

`st.title("Industrial Incident Intelligence")` placeholder.

#### [NEW] [frontend/requirements.txt](file:///home/pato/Desktop/iii_poc/frontend/requirements.txt)

`streamlit`.

---

### Oracle Init Scripts

> [!IMPORTANT]
> Oracle XE (`gvenzl/oracle-xe`) auto-runs scripts from `/docker-entrypoint-initdb.d/` in alphabetical order on first start. Scripts must be idempotent (use `CREATE TABLE ... IF NOT EXISTS` or equivalent `EXECUTE IMMEDIATE` guards).

#### [NEW] [oracle/init/01_schema.sql](file:///home/pato/Desktop/iii_poc/oracle/init/01_schema.sql)

Creates 4 tables (with `IF NOT EXISTS`-style guards):

| Table | Key Columns |
|---|---|
| `CELDAS_ELECTROLISIS` | id, serie, voltaje_actual, temperatura_banio, amperaje_actual, estado, updated_at |
| `INCIDENCIAS_LOG` | id, celda_id, log_tecnico, fecha |
| `ALERTAS_OPERATIVAS` | id, celda_id, incidencia_id, tipo_alerta, severidad, regla_disparo, estado_alerta, fecha_deteccion |
| `DIAGNOSTICOS_IA` | id, alerta_id, analisis_ia, recomendacion_corta, modelo, latencia_ms, fecha_generacion |

Sequences and triggers for auto-increment PKs.

#### [NEW] [oracle/init/02_seed.sql](file:///home/pato/Desktop/iii_poc/oracle/init/02_seed.sql)

Inserts 20 rows into `CELDAS_ELECTROLISIS` with realistic sensor values. All cells start in `Operativa` state. Mixed series (A, B).

#### [NEW] [oracle/init/03_procedure.sql](file:///home/pato/Desktop/iii_poc/oracle/init/03_procedure.sql)

`PROCESS_INCIDENT(p_celda_id IN NUMBER, p_log_tecnico IN VARCHAR2)`

Steps:
1. Insert into `INCIDENCIAS_LOG`
2. Read current `voltaje_actual`, `temperatura_banio`, `amperaje_actual` from `CELDAS_ELECTROLISIS`
3. Evaluate rules:
   - Voltage > 5.5 V → alert `VOLTAJE_ALTO` / severity `ALTA`
   - Temperature > 970°C → alert `TEMPERATURA_ALTA` / severity `ALTA`
   - Amperage outside [140000–160000 A] → alert `AMPERAJE_ANORMAL` / severity `MEDIA`
4. For each rule triggered: INSERT into `ALERTAS_OPERATIVAS`
5. If any alert triggered: UPDATE `CELDAS_ELECTROLISIS` SET `estado = 'Alerta'`, `updated_at = SYSDATE`
6. COMMIT

---

## Verification Plan

### Automated (docker-compose)

```bash
# 1. Start all services
cd /home/pato/Desktop/iii_poc
docker-compose up -d

# 2. Wait for Oracle to initialize (~60s), then check health
docker-compose logs oracle | grep "DATABASE IS READY TO USE"

# 3. Confirm backend health endpoint
curl http://localhost:8000/health
# Expected: {"status": "ok"}

# 4. Verify Oracle schema via sqlplus (inside container)
docker exec -it iii_poc-oracle-1 sqlplus system/oracle@XEPDB1 <<EOF
SELECT table_name FROM user_tables ORDER BY 1;
SELECT COUNT(*) FROM CELDAS_ELECTROLISIS;
EXIT;
EOF
# Expected: 4 tables, 20 rows

# 5. Test procedure manually
docker exec -it iii_poc-oracle-1 sqlplus system/oracle@XEPDB1 <<EOF
BEGIN
  PROCESS_INCIDENT(1, 'Test: high voltage detected');
END;
/
SELECT * FROM ALERTAS_OPERATIVAS;
EXIT;
EOF
```

### Manual

- Open `http://localhost:8501` → should show "Industrial Incident Intelligence" title.
- Open `http://localhost:8000/health` → should show `{"status": "ok"}`.
