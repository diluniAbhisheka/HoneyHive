"""Enterprise SaaS sidebar navigation shell for AllerGuard AI."""

import html
import streamlit as st
from frontend.theme import APP_NAME, TEAM_NAME, render_html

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

_MINI_SHIELD = (
    '<svg width="24" height="24" viewBox="0 0 36 36" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path d="M18 3L5 8.5V17.5C5 25.4 10.55 32.65 18 34.5C25.45 32.65 31 25.4 31 17.5V8.5L18 3Z" '
    'fill="var(--ag-bg-card)" stroke="var(--ag-accent)" stroke-width="2.2"/>'
    '<path d="M12.5 18.2L16.2 21.9L23.8 14.3" stroke="var(--ag-accent)" stroke-width="2.4" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)


def render_sidebar() -> str:
    """Render the grouped sidebar navigation and return the active page name."""
    with st.sidebar:
        render_html(
            f"""
            <div class="ag-sidebar-brand">
                {_MINI_SHIELD}
                <div>
                    <div style="font-size:0.98rem; font-weight:700; color:var(--ag-text); line-height:1.15;">{html.escape(APP_NAME)}</div>
                    <div style="font-size:0.72rem; color:var(--ag-text-muted); line-height:1.2;">{html.escape(TEAM_NAME)} &bull; Allergen QA</div>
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
