# Demo Flow – Industrial Incident Intelligence POC

This guide walks through a complete end-to-end demonstration of the system.

---

## Prerequisites

The full stack must be running:

```bash
docker compose up --build
```

Wait for Oracle to initialize (~2 minutes on first run). You can monitor the logs:

```bash
docker compose logs -f oracle
```

When you see `DATABASE IS READY TO USE`, Oracle is up.

---

## Step 1 – Open the Dashboard

Open `http://localhost:8501` in your browser.

**Expected state:**
- Page title: *Industrial Incident Intelligence*
- KPI row shows 20 total cells
- All or most cells show status **Operativa** (green)
- Simulation form is visible below the cell grid
- Recent Incidents table is empty or shows prior runs

---

## Step 2 – Observe Baseline Cell State

In the cell grid, observe the 20 electrolysis cells.

Each card shows:
- Cell ID and serie
- Voltage (V), temperature (°C), amperage (A)
- Current status badge (Operativa / Mantenimiento / Alerta)

At this point, all cells should reflect the seed data state — mostly operational, some in maintenance.

---

## Step 3 – Simulate a Normal Incident (No Alert)

In the **Simulate incident** form:

| Field | Value |
|-------|-------|
| Celda ID | `1` |
| Log técnico | `Routine inspection. All readings within normal range.` |
| Sensor overrides | *(leave at 0 — not used)* |

Click **Simular incidente**.

**Expected result:**
- Green banner: *Sin alerta – No alert triggered*
- Incidencia ID is shown
- No alert ID, no AI diagnosis
- Incidents table refreshes and shows the new entry
- Cell #1 status does not change

---

## Step 4 – Simulate a Critical Incident (Alert + AI Diagnosis)

In the **Simulate incident** form:

| Field | Value |
|-------|-------|
| Celda ID | `3` |
| Log técnico | `Abnormal noise detected. Possible anode effect beginning.` |
| Voltaje simulado | `500.0` |
| Temperatura simulada | `980.0` |
| Amperaje simulado | `220000` |

Click **Simular incidente**.

**Expected result:**
- Orange/red banner: *Alerta generada – Alert generated and AI diagnosis stored*
- Incidencia ID and Alerta ID are displayed
- AI diagnosis block appears with a short recommendation, for example:
  > *"Probable anode effect. Immediate voltage reduction recommended. Isolate cell and notify maintenance team."*
- Page refreshes automatically
- Cell #3 now shows status **Alerta** (red card in the grid)
- KPI row shows +1 Alerta

---

## Step 5 – Review Recent Incidents

Scroll down to the **Incidencias recientes** table.

**Expected state:**
- Both incidents from steps 3 and 4 are listed
- Step 3 entry has no tipo_alerta, no severidad, no AI recommendation (shown as `–`)
- Step 4 entry shows the alert type, severidad, and the AI recommendation

---

## Step 6 – Verify via API (Optional)

Check the backend directly:

```bash
# List cells – observe Cell #3 estado = 'Alerta'
curl -s http://localhost:8000/cells | python3 -m json.tool | grep -A5 '"id": 3'

# List last incidents
curl -s http://localhost:8000/incidents | python3 -m json.tool
```

The Swagger UI at `http://localhost:8000/docs` lets you execute any endpoint interactively.

---

## Resetting State

To reset the database to the seed state, restart the Oracle container:

```bash
docker compose down -v   # removes the Oracle volume
docker compose up --build
```

This re-runs the init scripts and restores the 20 cells to their original values.
