"""Reusable KPI metric card components."""

import html
import streamlit as st
from frontend.theme import render_html


def render_metric_card(
    label: str,
    value: str | int,
    footnote: str = "",
    tone: str = "default",
) -> None:
    """Render a styled KPI card with semantic border/value accent."""
    color_map = {
        "default": "var(--ag-text)",
        "teal": "var(--ag-accent-text)",
        "honey": "var(--ag-accent-text)",
        "blue": "var(--ag-info)",
        "success": "var(--ag-success)",
        "warning": "var(--ag-warning)",
        "critical": "var(--ag-critical)",
    }
    val_color = color_map.get(tone, "var(--ag-text)")
    foot_html = (
        f'<div class="ag-kpi-foot">{html.escape(footnote)}</div>'
        if footnote
        else ""
    )
    render_html(
        f"""
        <div class="ag-kpi">
            <div class="ag-kpi-label">{html.escape(label)}</div>
            <div class="ag-kpi-value" style="color:{val_color};">{html.escape(str(value))}</div>
            {foot_html}
        </div>
        """
    )


def render_metric_row(metrics: list[dict]) -> None:
    """Render a responsive row of metric cards."""
    if not metrics:
        return
    cols = st.columns(len(metrics))
    for col, item in zip(cols, metrics):
        with col:
            render_metric_card(
                label=item.get("label", ""),
                value=item.get("value", "0"),
                footnote=item.get("footnote", ""),
                tone=item.get("tone", "default"),
            )
