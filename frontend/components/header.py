"""Compact enterprise application header with brand mark, status pills, and reset action."""

import html
import streamlit as st

from frontend.components.status_indicators import status_badge_html
from frontend.theme import APP_NAME, APP_TAGLINE, EVENT_NAME, TEAM_NAME, render_html

_SHIELD_SVG = (
    '<svg width="32" height="32" viewBox="0 0 36 36" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-hidden="true" style="flex-shrink:0;">'
    '<path d="M18 3L5 8.5V17.5C5 25.4 10.55 32.65 18 34.5C25.45 32.65 31 25.4 31 17.5V8.5L18 3Z" '
    'fill="var(--ag-bg-secondary)" stroke="var(--ag-accent)" stroke-width="2"/>'
    '<path d="M12.5 18.2L16.2 21.9L23.8 14.3" stroke="var(--ag-accent)" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)


def render_header(on_reset_callback) -> None:
    """Render the persistent compact application header and reset confirmation."""
    assessment = st.session_state.get("active_assessment")
    case_id = (
        assessment.get("case_id", "UNASSIGNED")
        if assessment
        else "No Active Case"
    )
    result = st.session_state.get("assessment_result") or {}
    app_mode = result.get("mode")
    workflow_status = result.get("workflow_status")
    backend_status = st.session_state.get(
        "backend_status", "Backend Modules Ready (Simulated Mode)"
    )
    short_backend = (
        "Backend Ready"
        if "Ready" in backend_status
        else "Backend Unavailable"
    )
    qa_decision = st.session_state.get("qa_review", {}).get(
        "decision", "Review pending"
    )

    if not result:
        mode_badge = status_badge_html(
            "PENDING",
            "Ready",
        )
    elif app_mode == "LIVE":
        if workflow_status == "FAILED":
            mode_badge = status_badge_html(
                "FAILED",
                "Live Mode - Failed",
            )
        elif workflow_status == "COMPLETED":
            mode_badge = status_badge_html(
                "COMPLETED",
                "Live Mode",
            )
        else:
            mode_badge = status_badge_html(
                "RUNNING",
                "Live Mode",
            )
    elif app_mode == "SIMULATED" or result.get("is_fixture_result"):
        mode_badge = status_badge_html(
            "SIMULATED",
            "Simulated Mode",
        )
    else:
        mode_badge = status_badge_html(
            "PENDING",
            "Mode Unknown",
        )
    backend_badge = (
        f'<span class="ag-badge ag-badge-teal">'
        f'<span aria-hidden="true">●</span>'
        f'<span>{html.escape(short_backend)}</span>'
        f"</span>"
    )
    case_badge = (
        f'<span class="ag-badge">'
        f'<span aria-hidden="true">#</span>'
        f'<span>{html.escape(str(case_id))}</span>'
        f"</span>"
    )
    qa_badge = status_badge_html(qa_decision)

    col_main, col_reset = st.columns([6.3, 1.2], vertical_alignment="center")
    with col_main:
        render_html(
            f"""
            <div class="ag-header">
                <div class="ag-brand">
                    {_SHIELD_SVG}
                    <div>
                        <div class="ag-brand-title">
                            <span>{html.escape(APP_NAME)}</span>
                            <span class="ag-brand-team">{html.escape(TEAM_NAME)} &bull; {html.escape(EVENT_NAME)}</span>
                        </div>
                        <div class="ag-brand-sub">{html.escape(APP_TAGLINE)}</div>
                    </div>
                </div>
                <div class="ag-header-meta">
                    {case_badge}
                    {mode_badge}
                    {backend_badge}
                    {qa_badge}
                </div>
            </div>
            """
        )

    with col_reset:
        if st.button(
            "Reset",
            key="hdr_reset_btn",
            icon=":material/restart_alt:",
            use_container_width=True,
            help="Reset active assessment, findings, and QA review state",
        ):
            st.session_state["confirm_reset"] = True

    if st.session_state.get("confirm_reset"):
        with st.container(border=True):
            st.warning(
                "Resetting will clear the active assessment, agent findings, and unsaved QA review state."
            )
            c1, c2, _ = st.columns([1.2, 1.2, 4])
            with c1:
                if st.button(
                    "Confirm Reset",
                    key="hdr_confirm_reset_btn",
                    type="primary",
                    use_container_width=True,
                ):
                    on_reset_callback()
                    st.session_state["confirm_reset"] = False
                    st.rerun()
            with c2:
                if st.button(
                    "Cancel",
                    key="hdr_cancel_reset_btn",
                    use_container_width=True,
                ):
                    st.session_state["confirm_reset"] = False
                    st.rerun()
