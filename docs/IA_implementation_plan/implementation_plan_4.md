# Phase 5 – Streamlit Dashboard

Build a clean, simple Streamlit dashboard that consumes the existing FastAPI backend. No backend changes. No business logic duplication.

## Proposed Changes

---

### Frontend

#### [MODIFY] [app.py](file:///home/pato/Desktop/iii_poc/frontend/app.py)

Full rewrite of the placeholder. Structure:

1. **Config** – read `BACKEND_BASE_URL` from env (default `http://localhost:8000`)
2. **Helper functions** – `fetch_cells()`, `fetch_incidents()`, [simulate_incident(payload)](file:///home/pato/Desktop/iii_poc/backend/app/api/incidents.py#49-150), each returning data or raising a user-friendly error
3. **Header** – page title + short POC description
4. **KPI summary** – `st.metric` tiles: total cells, operativas, mantenimiento, alerta
5. **Cells grid** – `st.columns(4)` layout, 20 cell cards using `st.container` + coloured status badges via markdown
6. **Simulation form** – `st.form` with celda_id, log_tecnico, optional voltage/temp/amperage; calls POST /simulate-incident; shows success/error/alert/AI summary
7. **Recent incidents table** – loads GET /incidents; renders as `st.dataframe` with nullable fields handled gracefully
8. **Error handling** – `requests.exceptions.ConnectionError` → friendly "Backend unavailable" message; any non-2xx → show API error detail

#### [MODIFY] [requirements.txt](file:///home/pato/Desktop/iii_poc/frontend/requirements.txt)

Add `requests` (currently only `streamlit` is listed).

---

### Config / Docker

#### [MODIFY] [.env.example](file:///home/pato/Desktop/iii_poc/.env.example)

Add `BACKEND_BASE_URL=http://backend:8000` comment block for Phase 5.

No changes to [frontend/Dockerfile](file:///home/pato/Desktop/iii_poc/frontend/Dockerfile) or [docker-compose.yml](file:///home/pato/Desktop/iii_poc/docker-compose.yml) needed — the frontend service already mounts the source and exposes port 8501.

---

### Documentation

#### [MODIFY] [README.md](file:///home/pato/Desktop/iii_poc/README.md)

Minimal addition: mention Streamlit dashboard at `http://localhost:8501` and brief demo flow (if a README already exists).

---

## Verification Plan

### Automated smoke test (browser subagent)

After writing the files, launch a browser subagent that:
1. Opens `http://localhost:8501` (if stack is running)
2. Verifies the page loads with title, KPIs, and cells grid
3. Screenshots the result

> [!NOTE]
> This requires the full Docker Compose stack to be running. If it's not running, the subagent will capture the Streamlit "backend unavailable" error message, which also verifies graceful error handling.

### Manual verification steps

1. Start stack: `docker compose up --build`
2. Open `http://localhost:8501` in browser
3. Verify:
   - Header and description are visible
   - KPI row (total / operativas / mantenimiento / alerta) shows correct counts
   - 20 cell cards are displayed in a grid
   - Status colors differ per estado (Operativa / Mantenimiento / Alerta)
4. Fill in simulation form → submit → see success or error message
5. Scroll to incidents table → verify recent incidents are shown
6. If AI diagnosis was returned, verify it appears in the simulation result
