# Implementation Plan – Industrial Incident Intelligence POC

## General Strategy

This project follows a spec-driven development approach.

Each phase must:
- remain simple
- respect the project spec
- avoid overengineering
- produce working increments

---

## Phase 1 – Project Setup

### Goals
- Create repository structure
- Configure Docker Compose
- Add base services

### Tasks
- Create folder structure
- Create docker-compose.yml
- Add backend Dockerfile
- Add frontend Dockerfile
- Add .env.example

### Output
- Project runs with empty services

---

## Phase 2 – Oracle Database & PL/SQL

### Goals
- Define schema
- Seed initial data
- Implement core procedure

### Tasks
- Create tables:
  - CELDAS_ELECTROLISIS
  - INCIDENCIAS_LOG
  - ALERTAS_OPERATIVAS
  - DIAGNOSTICOS_IA

- Insert seed data (20 cells)

- Implement PL/SQL procedure:
  PROCESS_INCIDENT

### Procedure Responsibilities
- Insert log
- Read current cell values
- Evaluate rules:
  - high voltage
  - high temperature
  - abnormal amperage
- Create alert if needed
- Update cell status

### Output
- DB initialized
- Procedure callable

---

## Phase 3 – Backend (FastAPI)

### Goals
- Connect to Oracle
- Expose endpoints

### Tasks
- Setup FastAPI app
- Implement OracleService (python-oracledb)
- Create endpoints:
  - GET /health
  - GET /cells
  - POST /simulate-incident
  - GET /incidents

- Call PL/SQL procedure from backend

### Output
- Backend connected to Oracle
- Procedure callable via API

---

## Phase 4 – AI Integration

### Goals
- Add AI diagnostics

### Tasks
- Implement AIService
- Create prompt with industrial context
- Call OpenAI API
- Parse response
- Save into DIAGNOSTICOS_IA

### Output
- AI diagnosis stored in DB

---

## Phase 5 – Frontend (Streamlit)

### Goals
- Create demo dashboard

### Tasks
- Display cells grid
- Color states
- Add "Simulate Critical Failure" button
- Show:
  - logs
  - alerts
  - AI diagnosis

### Output
- Fully working demo UI

---

## Phase 6 – Documentation & Polish

### Goals
- Improve presentation

### Tasks
- Write README.md
- Add architecture doc
- Add demo flow doc
- Add screenshots placeholders

### Output
- GitHub-ready project

---

## Execution Rules

- Do not skip phases
- Do not implement future phases early
- Keep code simple
- Validate each phase before continuing

---

## Definition of Done

The project is complete when:

- All phases are implemented
- Full flow works:
  UI → API → PL/SQL → AI → DB → UI
- Project runs locally with one command
- Code is readable and organized
- Documentation is clear
