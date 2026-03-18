# Screenshots – Placeholder

This file lists the screenshots that should be captured for the project README and documentation.

All images should be saved in `docs/screenshots/`.

---

## dashboard.png

**What to capture:**
The full Streamlit dashboard in its baseline state.

Include:
- Page header and description
- KPI row (total, operativas, mantenimiento, alerta counts)
- The 20-cell grid with at least one cell in each status (green / yellow / red)

**Suggested state before capture:**
Run one critical simulation so at least one cell shows Alerta.

---

## simulation.png

**What to capture:**
The simulation panel immediately after a critical incident submission.

Include:
- The simulation form (filled in with realistic values)
- The alert result banner (orange/red)
- The shown Incidencia ID and Alerta ID
- The AI diagnosis block with the OpenAI recommendation

**Suggested input:**
- Celda ID: 3
- Log técnico: "Abnormal noise detected. Possible anode effect beginning."
- Voltaje simulado: 500.0
- Temperatura simulada: 980.0
- Amperaje simulado: 220000

---

## ai_diagnosis.png

**What to capture:**
A close-up of the AI diagnosis result block.

Include:
- The blue info box with the 🤖 label
- The full recommendation text from OpenAI
- If possible, the alert type and severity shown above it

This screenshot illustrates the core value proposition: combining PL/SQL rule evaluation with AI-generated diagnostics.

---

## incidents_table.png *(optional)*

**What to capture:**
The recent incidents table after several simulations.

Include:
- A mix of incidents: some with alerts and AI recommendations, some without
- Visible columns: ID, Celda, Fecha, Tipo alerta, Severidad, Log técnico, Recomendación IA
- The `–` placeholders for rows with no alert

---

## How to capture

1. Ensure the full stack is running: `docker compose up`
2. Follow the demo flow in `docs/demo-flow.md` to reach the desired state
3. Use your OS screenshot tool or a browser extension
4. Save images to `docs/screenshots/`
5. Update `README.md` to embed them using standard markdown:
   ```markdown
   ![Dashboard overview](docs/screenshots/dashboard.png)
   ```
