# Industrial Incident Intelligence – Aluar POC

Hybrid Oracle PL/SQL + FastAPI + OpenAI proof of concept for industrial incident detection and AI-powered diagnostics, inspired by aluminum electrolysis operations at Aluar.

---

## Overview

Industrial facilities generate a constant stream of sensor data. When anomalies occur, detecting them quickly and generating actionable guidance is critical.

This POC demonstrates how enterprise database logic (PL/SQL) can be combined with a modern API layer and AI to build a simple but realistic incident intelligence system:

- **Oracle PL/SQL** evaluates anomaly rules and manages alerts inside a single transactional procedure
- **FastAPI** orchestrates the flow: triggering PL/SQL, calling OpenAI, persisting results
- **OpenAI** acts as a senior process engineer, producing concise, operational diagnostics
- **Streamlit** provides a clean dashboard for observation and demo

The entire stack runs locally with Docker Compose.

---

## Key Features

- PL/SQL-based anomaly detection (voltage, temperature, amperage thresholds)
- AI-generated diagnostics using the OpenAI API
- Transaction-safe hybrid architecture (single commit / full rollback)
- Streamlit operational dashboard with live cell status
- Incident simulation with optional sensor value overrides
- Fully local, reproducible setup via Docker Compose

---

## Architecture

```
[Streamlit]  →  GET /cells, POST /simulate-incident, GET /incidents
                        ↓
               [FastAPI backend]
                ↙            ↘
       [Oracle XE + PL/SQL]   [OpenAI API]
       PROCESS_INCIDENT        AI diagnosis
       CELDAS_ELECTROLISIS     DIAGNOSTICOS_IA
       ALERTAS_OPERATIVAS
```

| Layer | Technology | Responsibility |
|-------|-----------|----------------|
| Database | Oracle XE 21 + PL/SQL | Source of truth, anomaly rules, alerts, cell state |
| Backend | FastAPI + python-oracledb | Orchestration, REST API, transaction control |
| AI | OpenAI API | Diagnostic generation for confirmed alerts |
| Frontend | Streamlit | Visualization, incident simulation UI |
| Infra | Docker Compose | Local container orchestration |

See [docs/architecture.md](docs/architecture.md) for full detail.

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Database | Oracle XE 21c |
| Procedural logic | PL/SQL |
| Backend | FastAPI (Python 3.11) |
| DB driver | python-oracledb |
| AI client | OpenAI Python SDK |
| Frontend | Streamlit |
| Containerization | Docker Compose |

---

## Project Structure

```
.
├── backend/
│   ├── app/
│   │   ├── api/          # REST endpoints (/health, /cells, /simulate-incident, /incidents)
│   │   ├── schemas/      # Pydantic request/response models
│   │   ├── services/     # Oracle connection, incident logic, AI service
│   │   └── config.py     # Environment-based configuration
│   └── main.py           # FastAPI app entry point
│
├── frontend/
│   └── app.py            # Streamlit dashboard (single file)
│
├── oracle/
│   └── init/             # DDL scripts, seed data, PROCESS_INCIDENT procedure
│
├── docs/
│   ├── project-spec.md
│   ├── implementation-plan.md
│   ├── architecture.md
│   ├── demo-flow.md
│   └── screenshots-placeholder.md
│
├── docker-compose.yml
└── .env.example
```

---

## Local Setup

### Prerequisites

- Docker and Docker Compose
- An OpenAI API key

### Steps

**1. Clone the repository**

```bash
git clone <repo-url>
cd iii_poc
```

**2. Configure environment**

```bash
cp .env.example .env
```

Open `.env` and set your key:

```
OPENAI_API_KEY=sk-your-real-key-here
```

**3. Start the stack**

```bash
docker compose up --build
```

> Oracle XE takes approximately 2 minutes to initialize on the first run. The backend will wait for it automatically.

**4. Access the services**

| Service | URL |
|---------|-----|
| Streamlit dashboard | http://localhost:8501 |
| FastAPI (Swagger UI) | http://localhost:8000/docs |
| Backend health check | http://localhost:8000/health |

---

## Demo Flow

See [docs/demo-flow.md](docs/demo-flow.md) for a detailed walkthrough.

**Quick summary:**

1. Open `http://localhost:8501` — observe 20 cells, current status, KPI counts
2. Submit a normal incident log — no alert triggered, incident is recorded
3. Submit a log with high sensor overrides (e.g. voltage 500V, temp 980°C) — alert is generated
4. Observe the AI diagnosis in the simulation result panel
5. Scroll to *Recent Incidents* — see the full history with AI recommendations

---

## Example Requests

**Simulate a normal incident (no alert expected):**

```bash
curl -s -X POST http://localhost:8000/simulate-incident \
  -H "Content-Type: application/json" \
  -d '{"celda_id": 1, "log_tecnico": "Routine inspection. All readings within normal range."}' \
  | python3 -m json.tool
```

**Simulate a critical incident (alert + AI diagnosis expected):**

```bash
curl -s -X POST http://localhost:8000/simulate-incident \
  -H "Content-Type: application/json" \
  -d '{
    "celda_id": 3,
    "log_tecnico": "Abnormal noise detected. Possible anode effect beginning.",
    "voltaje_sim": 500.0,
    "temperatura_sim": 980.0,
    "amperaje_sim": 220000
  }' \
  | python3 -m json.tool
```

---

## Screenshots

See [docs/screenshots-placeholder.md](docs/screenshots-placeholder.md).

| Screenshot | Description |
|-----------|-------------|
| `dashboard.png` | Full dashboard overview with cell grid and KPI row |
| `simulation.png` | Simulation form with a critical incident result |
| `ai_diagnosis.png` | AI diagnosis panel showing OpenAI recommendation |

---

## Design Decisions

**Why PL/SQL for anomaly detection?**
The use case is inspired by environments where Oracle is already the system of record. Keeping detection logic inside the database ensures consistency, transactional integrity, and a clear demonstration of how PL/SQL fits in a modern architecture.

**Why FastAPI as orchestration layer?**
FastAPI is lightweight and explicit. It handles the sequence: trigger PL/SQL → gather context → call OpenAI → persist result — in a readable, maintainable way without hiding the flow behind a framework.

**Why is transaction control in Python, not PL/SQL?**
The transaction spans PL/SQL execution, an external API call (OpenAI), and a DB insert (DIAGNOSTICOS_IA). PL/SQL cannot coordinate across all three. Owning the commit in Python gives a clean single-commit / full-rollback guarantee across the entire flow.

**Why Streamlit for the UI?**
This is a POC. Streamlit allows a functional, easy-to-screenshot dashboard in a single file without frontend complexity. The real production UI would likely be Oracle APEX.

---

## Future Improvements

- Replace FastAPI with Oracle ORDS for a fully Oracle-native API layer
- Replace Streamlit with Oracle APEX for the operational interface
- Move AI calls to an Oracle integration layer (Database Actions, APEX AI)
- Add predictive maintenance models based on historical sensor trends
- Add event streaming for real-time anomaly detection
