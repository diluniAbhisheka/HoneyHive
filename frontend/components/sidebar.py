"""Enterprise SaaS sidebar navigation shell for HoneyHive."""

import html
import streamlit as st
from frontend.theme import APP_NAME, APP_SUBTITLE, honeyhive_logo_svg, render_html

WORKSPACE_PAGES = [
    ("Overview", ":material/dashboard:"),
    ("New Assessment", ":material/add_circle:"),
    ("AI Agent Analysis", ":material/account_tree:"),
    ("Risk Assessment", ":material/warning:"),
    ("Evidence Centre", ":material/folder_open:"),
    ("Human QA Review", ":material/verified_user:"),
    ("Benchmarking", ":material/analytics:"),
]

SYSTEM_PAGES = [
    ("About the System", ":material/info:"),
]

ALL_PAGE_NAMES = [p[0] for p in WORKSPACE_PAGES + SYSTEM_PAGES]

def render_sidebar() -> str:
    """Render the grouped sidebar navigation and return the active page name."""
    with st.sidebar:
        render_html(
            f"""
            <div class="ag-sidebar-brand">
                {honeyhive_logo_svg(28)}
                <div>
                    <div style="font-size:1.0rem; font-weight:700; color:var(--ag-text); line-height:1.15; letter-spacing:-0.01em;">{html.escape(APP_NAME)}</div>
                    <div style="font-size:0.71rem; color:var(--ag-text-sec); line-height:1.25;">{html.escape(APP_SUBTITLE)}</div>
                </div>
            </div>
            """
        )

        render_html('<div class="ag-sidebar-section">Workspace</div>')
        current_page = st.session_state.get("current_page", "Overview")

        for name, icon in WORKSPACE_PAGES:
            is_active = current_page == name
            if st.button(
                name,
                key=f"nav_{name}",
                icon=icon,
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state["current_page"] = name
                st.rerun()

        render_html('<div class="ag-sidebar-section">System</div>')
        for name, icon in SYSTEM_PAGES:
            is_active = current_page == name
            if st.button(
                name,
                key=f"nav_{name}",
                icon=icon,
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state["current_page"] = name
                st.rerun()

        st.markdown("---")
        st.caption("Appearance: use the top-right menu → System, Light or Dark. If a diagram retains its previous colors, refresh appearance.")
        st.button("Refresh appearance", key="refresh_appearance", use_container_width=True)
        assessment = st.session_state.get("active_assessment")
        if assessment:
            st.caption(f"Active Case: `{assessment.get('case_id', 'UNASSIGNED')}`")
            st.caption(f"Trigger: `{assessment.get('trigger_type', 'N/A')}`")
        else:
            st.caption("No active assessment loaded.")

    return st.session_state.get("current_page", "Overview")
