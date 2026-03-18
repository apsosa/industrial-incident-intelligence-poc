"""
frontend/app.py
Streamlit demo dashboard for Industrial Incident Intelligence – Aluar POC.

Consumes:
  GET  /health
  GET  /cells
  POST /simulate-incident
  GET  /incidents

All business logic lives in the FastAPI backend.
"""

import os

import requests
import streamlit as st

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000").rstrip("/")

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Industrial Incident Intelligence – Aluar POC",
    page_icon="⚡",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def fetch_cells() -> list[dict]:
    """Load all electrolysis cells from the backend."""
    resp = requests.get(f"{BACKEND_BASE_URL}/cells", timeout=10)
    resp.raise_for_status()
    return resp.json()


def fetch_incidents() -> list[dict]:
    """Load the 20 most recent incidents from the backend."""
    resp = requests.get(f"{BACKEND_BASE_URL}/incidents", timeout=10)
    resp.raise_for_status()
    return resp.json()


def simulate_incident(payload: dict) -> dict:
    """Call POST /simulate-incident and return the response body."""
    resp = requests.post(
        f"{BACKEND_BASE_URL}/simulate-incident",
        json=payload,
        timeout=60,  # AI diagnosis may take a few seconds
    )
    resp.raise_for_status()
    return resp.json()


def backend_is_up() -> bool:
    """Quick health check."""
    try:
        r = requests.get(f"{BACKEND_BASE_URL}/health", timeout=5)
        return r.status_code == 200
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Status styling helpers
# ---------------------------------------------------------------------------

STATUS_COLORS = {
    "Operativa":    ("#d4edda", "#155724"),   # green background / text
    "Mantenimiento": ("#fff3cd", "#856404"),  # yellow
    "Alerta":       ("#f8d7da", "#721c24"),   # red
}

def status_badge(estado: str) -> str:
    """Return an inline HTML badge for a cell status."""
    bg, fg = STATUS_COLORS.get(estado, ("#e2e3e5", "#383d41"))
    return (
        f'<span style="background:{bg};color:{fg};padding:2px 8px;'
        f'border-radius:4px;font-size:0.8em;font-weight:600;">{estado}</span>'
    )


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.title("⚡ Industrial Incident Intelligence")
st.markdown(
    "**Aluar POC** – Hybrid Oracle PL/SQL + FastAPI + OpenAI proof of concept "
    "for electrolysis cell monitoring, incident detection, and AI-powered diagnostics."
)
st.divider()

# ---------------------------------------------------------------------------
# Backend availability check
# ---------------------------------------------------------------------------

if not backend_is_up():
    st.error(
        "⚠️ Backend is not reachable at **{}**.\n\n"
        "Make sure the full stack is running: `docker compose up`".format(BACKEND_BASE_URL)
    )
    st.stop()

# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

try:
    cells = fetch_cells()
except requests.exceptions.RequestException as e:
    st.error(f"Failed to load cells: {e}")
    st.stop()

try:
    incidents = fetch_incidents()
except requests.exceptions.RequestException as e:
    st.warning(f"Failed to load incidents: {e}")
    incidents = []

# ---------------------------------------------------------------------------
# KPI summary
# ---------------------------------------------------------------------------

total = len(cells)
operativas    = sum(1 for c in cells if c["estado"] == "Operativa")
mantenimiento = sum(1 for c in cells if c["estado"] == "Mantenimiento")
alerta        = sum(1 for c in cells if c["estado"] == "Alerta")

col_t, col_o, col_m, col_a = st.columns(4)
col_t.metric("Total celdas", total)
col_o.metric("✅ Operativas",    operativas)
col_m.metric("🔧 Mantenimiento", mantenimiento)
col_a.metric("🚨 Alertas",       alerta)

st.divider()

# ---------------------------------------------------------------------------
# Cells grid  (4 columns × 5 rows)
# ---------------------------------------------------------------------------

st.subheader("🔋 Estado de celdas")

COLS = 4
grid_cols = st.columns(COLS)

for idx, cell in enumerate(cells):
    col = grid_cols[idx % COLS]
    bg, fg = STATUS_COLORS.get(cell["estado"], ("#e2e3e5", "#383d41"))

    with col:
        st.markdown(
            f"""
            <div style="
                border:1px solid #dee2e6;
                border-left:4px solid {fg};
                border-radius:6px;
                padding:10px 12px;
                margin-bottom:10px;
                background:#fafafa;
            ">
                <strong>Celda #{cell['id']}</strong>
                &nbsp;&nbsp;{status_badge(cell['estado'])}<br/>
                <small style="color:#6c757d;">Serie: {cell['serie']}</small><br/>
                <small>⚡ {cell['voltaje_actual']} V &nbsp;|&nbsp;
                       🌡️ {cell['temperatura_banio']} °C &nbsp;|&nbsp;
                       ⚙️ {cell['amperaje_actual']} A</small>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.divider()

# ---------------------------------------------------------------------------
# Simulation panel
# ---------------------------------------------------------------------------

st.subheader("🛠 Simular incidente")

with st.form("simulate_form"):
    st.markdown("Ingrese los parámetros del incidente a simular.")

    celda_id   = st.selectbox("Celda ID", options=[c["id"] for c in cells])
    log_tecnico = st.text_area(
        "Log técnico",
        placeholder="Describe the observed anomaly…",
        height=100,
    )

    st.markdown("**Parámetros opcionales** (dejar en 0 para omitir)")
    oc1, oc2, oc3 = st.columns(3)
    voltaje_sim    = oc1.number_input("Voltaje simulado (V)",    min_value=0.0, value=0.0, step=0.1)
    temperatura_sim = oc2.number_input("Temperatura simulada (°C)", min_value=0.0, value=0.0, step=0.1)
    amperaje_sim   = oc3.number_input("Amperaje simulado (A)",   min_value=0,   value=0,   step=1)

    submitted = st.form_submit_button("🚀 Simular incidente", use_container_width=True)

if submitted:
    if not log_tecnico.strip():
        st.warning("El log técnico no puede estar vacío.")
    else:
        payload: dict = {
            "celda_id":    celda_id,
            "log_tecnico": log_tecnico.strip(),
        }
        if voltaje_sim    > 0: payload["voltaje_sim"]     = voltaje_sim
        if temperatura_sim > 0: payload["temperatura_sim"] = temperatura_sim
        if amperaje_sim   > 0: payload["amperaje_sim"]    = amperaje_sim

        with st.spinner("Procesando incidente…"):
            try:
                result = simulate_incident(payload)
            except requests.exceptions.HTTPError as e:
                try:
                    detail = e.response.json().get("detail", str(e))
                except Exception:
                    detail = str(e)
                st.error(f"Error al simular: {detail}")
                result = None
            except requests.exceptions.RequestException as e:
                st.error(f"No se pudo conectar al backend: {e}")
                result = None

        if result:
            if result.get("alerta_generada"):
                st.warning(
                    f"🚨 **Alerta generada** – {result.get('message', '')}",
                    icon="🚨",
                )
            else:
                st.success(
                    f"✅ **Sin alerta** – {result.get('message', 'Incidente registrado')}",
                    icon="✅",
                )

            st.markdown(f"- **Incidencia ID:** `{result.get('incidencia_id')}`")
            if result.get("alerta_id"):
                st.markdown(f"- **Alerta ID:** `{result.get('alerta_id')}`")

            if result.get("ai_generated") and result.get("diagnostico_resumen"):
                st.info(
                    f"🤖 **Diagnóstico IA:** {result['diagnostico_resumen']}",
                    icon="🤖",
                )

            # Refresh data after simulation
            st.rerun()

st.divider()

# ---------------------------------------------------------------------------
# Recent incidents
# ---------------------------------------------------------------------------

st.subheader("📋 Incidencias recientes")

if not incidents:
    st.info("No hay incidencias registradas aún.")
else:
    import pandas as pd

    df = pd.DataFrame(incidents)

    # Keep and rename only the columns we want to show
    display_cols = {
        "incidencia_id":    "ID",
        "celda_id":         "Celda",
        "fecha":            "Fecha",
        "tipo_alerta":      "Tipo alerta",
        "severidad":        "Severidad",
        "log_tecnico":      "Log técnico",
        "recomendacion_corta": "Recomendación IA",
    }

    df = df[[c for c in display_cols if c in df.columns]].rename(columns=display_cols)

    # Truncate long text to keep the table readable
    for text_col in ("Log técnico", "Recomendación IA"):
        if text_col in df.columns:
            df[text_col] = df[text_col].fillna("–").apply(
                lambda s: s[:80] + "…" if isinstance(s, str) and len(s) > 80 else s
            )

    # Fill other nulls
    df = df.fillna("–")

    st.dataframe(df, use_container_width=True, hide_index=True)
