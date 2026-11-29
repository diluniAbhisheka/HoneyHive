"""Allergen findings and side-by-side label comparison component."""

from __future__ import annotations

import html
import streamlit as st

from frontend.components.status_indicators import status_badge_html
from frontend.theme import render_html


def _format_allergen_name(aid: str, allergen_map: dict) -> str:
    rec = allergen_map.get(aid)
    return f"{rec['name']} ({aid})" if rec else aid


def _chips_html(
    allergen_ids: list[str],
    allergen_map: dict,
    chip_class: str,
    highlight_ids: set[str] | None = None,
    highlight_class: str = "",
) -> str:
    if not allergen_ids:
        return '<span class="ag-card-sub">Not available / None</span>'
    parts = ['<div class="ag-chip-row">']
    hl = highlight_ids or set()
    for aid in allergen_ids:
        cls = highlight_class if aid in hl and highlight_class else chip_class
        label = html.escape(_format_allergen_name(aid, allergen_map))
        parts.append(f'<span class="ag-allergen-chip {cls}">{label}</span>')
    parts.append("</div>")
    return "".join(parts)


def render_allergen_breakdown(agent1_result: dict, allergen_map: dict) -> None:
    """Display confirmed, precautionary, newly introduced, and removed allergens separately."""
    affected = agent1_result.get("affected_products", [])
    if not affected:
        st.info("No affected products or allergen changes reported by Agent 1.")
        return

    for prod in affected:
        pid = prod.get("product_id", "N/A")
        pname = prod.get("product_name", "Not available")
        confirmed = prod.get("confirmed_allergen_ids", [])
        precautionary = prod.get("precautionary_allergen_ids", [])
        newly_added = prod.get("newly_introduced_allergen_ids", [])
        removed = prod.get("removed_allergen_ids", [])

        render_html(
            f"""
            <div class="ag-card">
                <div class="ag-card-title">{html.escape(pname)} ({html.escape(pid)})</div>
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:0.85rem; margin-top:0.55rem;">
                    <div>
                        <div class="ag-kpi-label">Confirmed Ingredient Allergens</div>
                        {_chips_html(confirmed, allergen_map, "ag-chip-confirmed")}
                    </div>
                    <div>
                        <div class="ag-kpi-label">Precautionary Allergens (May Contain)</div>
                        {_chips_html(precautionary, allergen_map, "ag-chip-precautionary")}
                    </div>
                    <div>
                        <div class="ag-kpi-label">Newly Introduced Allergens</div>
                        {_chips_html(newly_added, allergen_map, "ag-chip-missing")}
                    </div>
                    <div>
                        <div class="ag-kpi-label">Removed Allergens</div>
                        {_chips_html(removed, allergen_map, "ag-chip-unsupported")}
                    </div>
                </div>
            </div>
            """
        )


def render_side_by_side_label_comparison(
    label_verifications: list[dict],
    label_discrepancies: list[dict],
    recommended_actions: list[str],
    product_map: dict,
    allergen_map: dict,
) -> None:
    """Render side-by-side draft vs expected allergen label comparison."""
    if not label_verifications and not label_discrepancies:
        st.info("No label verification records or discrepancies available for this assessment.")
        return

    disc_by_prod = {}
    for d in label_discrepancies or []:
        disc_by_prod.setdefault(d.get("product_id"), []).append(d)

    for lv in label_verifications or []:
        pid = lv.get("product_id", "Not available")
        pname = product_map.get(pid, {}).get("product_name", "Not available")
        label_id = lv.get("label_id", "Not available")
        status = lv.get("verification_status", "INSUFFICIENT_EVIDENCE")

        declared = lv.get("declared_allergen_ids", [])
        expected = lv.get("expected_confirmed_allergen_ids", [])
        missing = lv.get("missing_allergen_ids", [])
        unsupported = lv.get("unsupported_allergen_ids", [])
        explanation = lv.get("explanation") or "Not available"

        render_html(
            f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin:0.6rem 0 0.4rem 0; flex-wrap:wrap; gap:0.5rem;">
                <div style="font-size:1rem; font-weight:700; color:var(--ag-text);">
                    {html.escape(pname)} ({html.escape(pid)}) &mdash; Label <code>{html.escape(label_id)}</code>
                </div>
                {status_badge_html(status)}
            </div>
            """
        )

        col_left, col_right = st.columns(2)
        with col_left:
            render_html(
                f"""
                <div class="ag-label-panel">
                    <div class="ag-kpi-label">Existing / Draft Product Label</div>
                    <div class="ag-card-sub">Label ID: <strong>{html.escape(label_id)}</strong></div>
                    <div style="margin-top:0.6rem; font-size:0.82rem; color:var(--ag-text-sec);">Declared Allergens:</div>
                    {_chips_html(declared, allergen_map, "ag-chip-confirmed", set(unsupported), "ag-chip-unsupported")}
                    <div style="margin-top:0.75rem; font-size:0.80rem; color:var(--ag-warning);">
                        Unsupported Declarations: {html.escape(', '.join(_format_allergen_name(a, allergen_map) for a in unsupported) or 'None')}
                    </div>
                </div>
                """
            )

        with col_right:
            render_html(
                f"""
                <div class="ag-label-panel">
                    <div class="ag-kpi-label">Expected Allergen Declarations (From Recipe Evidence)</div>
                    <div class="ag-card-sub">Confirmed ingredient allergens only (precautionary kept separate)</div>
                    <div style="margin-top:0.6rem; font-size:0.82rem; color:var(--ag-text-sec);">Expected Confirmed Allergens:</div>
                    {_chips_html(expected, allergen_map, "ag-chip-confirmed", set(missing), "ag-chip-missing")}
                    <div style="margin-top:0.75rem; font-size:0.80rem; color:var(--ag-critical);">
                        Missing Declarations: {html.escape(', '.join(_format_allergen_name(a, allergen_map) for a in missing) or 'None')}
                    </div>
                </div>
                """
            )

        with st.expander(f"Discrepancy Explanation, Evidence & Actions — {pid}"):
            st.write(f"**Verification Explanation:** {explanation}")
            for disc in disc_by_prod.get(pid, []):
                st.warning(
                    f"[{disc.get('priority', 'UNKNOWN')}] {disc.get('discrepancy_type')}: "
                    f"{disc.get('explanation', 'Not available')}"
                )
            refs = lv.get("evidence", [])
            if refs:
                st.markdown("**Evidence References**")
                for ref in refs:
                    render_html(
                        f'<div class="ag-excerpt"><strong>{html.escape(ref.get("source_id", "N/A"))}</strong>: '
                        f'{html.escape(ref.get("excerpt") or "No excerpt")}</div>'
                    )
            else:
                st.caption("Evidence references: Not available")

            if recommended_actions:
                st.markdown("**Recommended Actions**")
                for act in recommended_actions:
                    st.markdown(f"- {act}")
