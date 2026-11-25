"""About the System page for AllerGuard AI."""

from __future__ import annotations

import streamlit as st

from frontend.components.status_indicators import render_safety_notice
from frontend.services.backend_adapter import check_backend_readiness
from frontend.theme import APP_NAME, APP_TAGLINE, EVENT_NAME, TEAM_NAME


def render_about() -> None:
    """Render system architecture, team ownership, and safety governance information."""
    st.title(f"About {APP_NAME}")
    st.caption(f"{APP_TAGLINE} — {TEAM_NAME} ({EVENT_NAME})")

    render_safety_notice()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### System Architecture")
        st.markdown(
            """
            - **Evidence Processor (`tools/case_evidence.py`)**: Collects structured product, recipe,
              supplier specification, production line, and cleaning records into an indexed evidence package.
            - **Agent 1 — Ingredient & Recipe Intelligence**: Analyzes specification changes and identifies
              confirmed vs. precautionary allergens per affected product.
            - **Agent 2 — Production Risk Intelligence**: Evaluates shared production lines, potential
              cross-contact exposure, and cleaning record adequacy.
            - **Agent 3 — Independent Compliance Verifier**: Audits Agent 1 & Agent 2 findings against
              evidence, verifies draft labels, and triggers targeted rechecks when needed.
            - **Evidence Validation (`tools/agent_validation.py`)**: Cross-checks every cited `source_id`
              against `source_index` before final reporting.
            """
        )

    with c2:
        st.markdown("### Team & Integration Status")
        st.markdown(
            """
            - **Member 1 (Abhisheka — `Abhisheka` branch)**: AI agents, LangGraph workflow orchestration,
              evidence processing, structured output validation, single-agent baseline, and benchmarking.
            - **Member 2 (Shalitha — `Shalitha` branch)**: Streamlit frontend, dashboard UX, workflow
              visualization, label comparison, cross-contact network, evidence centre, and QA review.
            """
        )
        readiness = check_backend_readiness()
        st.markdown("### Backend Readiness Check")
        st.write(f"- **Status:** {readiness['status_label']}")
        st.write(f"- **Backend Modules Importable:** `{readiness['modules_available']}`")
        st.write(f"- **Live Gemini Execution Enabled:** `{readiness['live_execution_enabled']}`")
        st.write(f"- **Supported Document Formats:** `.txt` and text-based `.pdf` (no OCR)")
