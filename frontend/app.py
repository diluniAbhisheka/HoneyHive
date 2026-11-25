"""Main Streamlit entry point for AllerGuard AI."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure repository root is on sys.path when launched via `streamlit run frontend/app.py`
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from frontend.components.header import render_header
from frontend.components.sidebar import render_sidebar
from frontend.services.backend_adapter import check_backend_readiness
from frontend.theme import APP_NAME, inject_theme
from frontend.views.about import render_about
from frontend.views.agent_analysis import render_agent_analysis
from frontend.views.benchmarking import render_benchmarking
from frontend.views.evidence_centre import render_evidence_centre
from frontend.views.new_assessment import render_new_assessment
from frontend.views.overview import render_overview
from frontend.views.qa_review import render_qa_review
from frontend.views.risk_assessment import render_risk_assessment

st.set_page_config(
    page_title=f"{APP_NAME} | Allergen Verification",
    page_icon=":shield:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _init_session_state() -> None:
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Overview"
    if "app_mode" not in st.session_state:
        st.session_state["app_mode"] = "SIMULATED"
    if "backend_status" not in st.session_state:
        st.session_state["backend_status"] = check_backend_readiness()["status_label"]
    if "active_assessment" not in st.session_state:
        st.session_state["active_assessment"] = None
    if "assessment_result" not in st.session_state:
        st.session_state["assessment_result"] = None
    if "qa_review" not in st.session_state:
        st.session_state["qa_review"] = {
            "decision": "Review pending",
            "reviewer_name": "",
            "comments": "",
            "timestamp": "",
        }


def reset_assessment_state() -> None:
    """Clear active assessment, results, wizard progress, and QA review state."""
    for key in (
        "active_assessment",
        "assessment_result",
        "wizard_step",
        "wizard_data",
        "confirm_reset",
    ):
        st.session_state.pop(key, None)
    st.session_state["qa_review"] = {
        "decision": "Review pending",
        "reviewer_name": "",
        "comments": "",
        "timestamp": "",
    }


def main() -> None:
    _init_session_state()
    inject_theme()
    page = render_sidebar()
    render_header(on_reset_callback=reset_assessment_state)

    routes = {
        "Overview": render_overview,
        "New Assessment": render_new_assessment,
        "AI Agent Analysis": render_agent_analysis,
        "Risk Assessment": render_risk_assessment,
        "Evidence Centre": render_evidence_centre,
        "Human QA Review": render_qa_review,
        "Benchmarking": render_benchmarking,
        "About the System": render_about,
    }
    routes.get(page, render_overview)()


if __name__ == "__main__":
    main()
