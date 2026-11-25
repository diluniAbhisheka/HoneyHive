"""Evidence Centre workspace page."""

from __future__ import annotations

import streamlit as st

from frontend.components.evidence_viewer import (
    collect_evidence_rows,
    render_evidence_cards,
)
from frontend.components.status_indicators import (
    render_empty_state,
    render_simulated_banner,
)


def render_evidence_centre() -> None:
    """Render the Evidence Centre page."""
    st.title("Evidence Transparency Centre")
    st.caption(
        "Inspect source IDs, supporting excerpts, source_index validation status, "
        "missing evidence, and raw technical payloads."
    )

    render_simulated_banner()

    result = st.session_state.get("assessment_result")
    if not result or not result.get("final_report"):
        render_empty_state(
            "No Evidence Package Loaded",
            "Run a simulated assessment or load DEV-001 from Overview to inspect source "
            "documents, excerpts, and validation checks.",
        )
        return

    report = result["final_report"]
    rows = collect_evidence_rows(result)

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        f_agent = st.multiselect(
            "Agent",
            options=sorted({r["agent"] for r in rows}),
            key="ev_flt_agent",
        )
    with c2:
        f_prod = st.multiselect(
            "Product",
            options=sorted({r["product_id"] for r in rows}),
            key="ev_flt_prod",
        )
    with c3:
        f_type = st.multiselect(
            "Source Type",
            options=sorted({r["source_type"] for r in rows}),
            key="ev_flt_type",
        )
    with c4:
        f_val = st.multiselect(
            "Validation Status",
            options=sorted({r["validation_status"] for r in rows}),
            key="ev_flt_val",
        )
    with c5:
        f_find = st.text_input("Search Finding / Excerpt", key="ev_flt_text").strip().lower()

    filtered = [
        r
        for r in rows
        if (not f_agent or r["agent"] in f_agent)
        and (not f_prod or r["product_id"] in f_prod)
        and (not f_type or r["source_type"] in f_type)
        and (not f_val or r["validation_status"] in f_val)
        and (
            not f_find
            or f_find in r["finding"].lower()
            or f_find in r["excerpt"].lower()
            or f_find in r["source_id"].lower()
        )
    ]

    st.caption(f"Showing {len(filtered)} of {len(rows)} evidence reference(s). Registered sources in index: {report.get('registered_source_count', 0)}.")
    render_evidence_cards(filtered)

    missing = report.get("missing_evidence", [])
    unresolved = report.get("unresolved_validation_issues", [])
    if missing or unresolved:
        st.markdown("### Missing Evidence & Unresolved Validation Issues")
        for m in missing:
            st.warning(f"Missing evidence: {m}")
        for u in unresolved:
            st.error(f"Validation issue ({u.get('agent')}): {u.get('status')}")

    with st.expander("Technical Debugging: Registered Source Index & Final Report JSON"):
        st.markdown("**Source Index Keys**")
        st.write(sorted((result.get("source_index") or {}).keys()))
        st.markdown("**Final Report JSON**")
        st.json(report)
