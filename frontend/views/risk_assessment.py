"""Risk Assessment page: Allergen Findings, Label Discrepancies & Cross-Contact Network."""

from __future__ import annotations

import streamlit as st

from frontend.components.label_comparison import (
    render_allergen_breakdown,
    render_side_by_side_label_comparison,
)
from frontend.components.risk_network import render_cross_contact_network
from frontend.components.status_indicators import (
    render_empty_state,
    render_safety_notice,
    render_simulated_banner,
)
from frontend.services.mock_service import load_reference_data


def render_risk_assessment() -> None:
    """Render the Risk Assessment workspace."""
    st.title("Allergen Findings & Production Risk Assessment")
    st.caption(
        "Separated confirmed vs. precautionary allergen findings, side-by-side label discrepancy "
        "audit, and shared production line cross-contact exposure network."
    )

    render_simulated_banner()
    render_safety_notice()

    result = st.session_state.get("assessment_result")
    if not result or not result.get("final_report"):
        render_empty_state(
            "No Risk Assessment Data Available",
            "Run a simulated assessment in New Assessment or load DEV-001 from Overview to inspect "
            "allergen findings, label discrepancies, and cross-contact exposure.",
        )
        return

    ref = load_reference_data()
    report = result["final_report"]
    a1_res = (report.get("agent1_output") or {}).get("result") or {}
    a2_res = (report.get("agent2_output") or {}).get("result") or {}

    tab_labels, tab_allergens, tab_network = st.tabs(
        [
            "Label Discrepancy Comparison",
            "Allergen Intelligence",
            "Production Cross-Contact Network",
        ]
    )

    with tab_labels:
        render_side_by_side_label_comparison(
            label_verifications=report.get("label_verifications", []),
            label_discrepancies=report.get("label_discrepancies", []),
            recommended_actions=report.get("recommended_actions", []),
            product_map=ref["product_map"],
            allergen_map=ref["allergen_map"],
        )

    with tab_allergens:
        render_allergen_breakdown(a1_res, ref["allergen_map"])
        missing = report.get("missing_evidence", []) + a1_res.get("missing_evidence", [])
        uncertainties = report.get("uncertainties", []) + a1_res.get("uncertainties", [])
        if missing or uncertainties:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Missing Evidence**")
                for m in dict.fromkeys(missing):
                    st.warning(m)
            with c2:
                st.markdown("**Uncertainties / Conflicting Evidence**")
                for u in dict.fromkeys(uncertainties):
                    st.info(u)

    with tab_network:
        render_cross_contact_network(
            case=result.get("case", {}),
            agent2_result=a2_res,
            product_map=ref["product_map"],
            line_map=ref["line_map"],
            allergen_map=ref["allergen_map"],
        )
