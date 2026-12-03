"""LangGraph multi-agent orchestration visualization component."""

from __future__ import annotations

import html
import streamlit as st

from frontend.components.status_indicators import status_badge_html
from frontend.theme import is_light_theme, render_html


def _node_colors(status: str, light: bool) -> tuple[str, str]:
    """Return (border_color, fill_color) for a workflow node status."""
    if light:
        mapping = {
            "SUCCESS": ("#15803D", "#DCFCE7"),
            "COMPLETED": ("#15803D", "#DCFCE7"),
            "FAILED": ("#B91C1C", "#FEE2E2"),
            "RECHECK_REQUESTED": ("#B45309", "#FDE68A"),
            "INCOMPLETE_VERIFICATION": ("#B45309", "#FEF3C7"),
            "RUNNING": ("#D97706", "#FEF3C7"),
        }
        return mapping.get(status, ("#D97706", "#FFFFFF"))

    mapping = {
        "SUCCESS": ("#34D399", "#163024"),
        "COMPLETED": ("#34D399", "#163024"),
        "FAILED": ("#F87171", "#3B1A1A"),
        "RECHECK_REQUESTED": ("#FBBF24", "#3B2E14"),
        "INCOMPLETE_VERIFICATION": ("#FBBF24", "#3B2E14"),
        "RUNNING": ("#FBBF24", "#36302A"),
    }
    return mapping.get(status, ("#57534E", "#292524"))


def build_langgraph_dot(execution_log: list[dict], report: dict | None) -> str:
    """Build a Graphviz DOT diagram matching workflow/graph.py."""
    light = is_light_theme()

    log_map = {}
    for entry in execution_log or []:
        log_map[entry.get("node")] = entry.get("status", "NOT_STARTED")

    recheck_count = (report or {}).get("recheck_count", 0)
    wf_status = (report or {}).get("workflow_status", "NOT_STARTED")
    ver_status = (report or {}).get("verification_status", "")

    ev_status = log_map.get("evidence_processor", "NOT_STARTED")
    a1_status = log_map.get("agent1", "NOT_STARTED")
    a2_status = log_map.get("agent2", "NOT_STARTED")
    a3_status = log_map.get("agent3", "NOT_STARTED")
    rec_status = "RECHECK_REQUESTED" if recheck_count > 0 or log_map.get("prepare_recheck") else "NOT_STARTED"
    fin_status = (
        "INCOMPLETE_VERIFICATION"
        if wf_status == "FAILED" or ver_status == "FINAL_VERIFICATION_INCOMPLETE"
        else ("COMPLETED" if wf_status == "COMPLETED" else "NOT_STARTED")
    )

    ev_c, ev_bg = _node_colors(ev_status, light)
    a1_c, a1_bg = _node_colors(a1_status, light)
    a2_c, a2_bg = _node_colors(a2_status, light)
    a3_c, a3_bg = _node_colors(a3_status, light)
    rc_c, rc_bg = _node_colors(rec_status, light)
    fn_c, fn_bg = _node_colors(fin_status, light)
    qa_c, qa_bg = ("#B45309", "#FDE68A") if light else ("#FBBF24", "#3B2E14")

    node_font = "#442A17" if light else "#FAF5E9"
    edge_color = "#78716C" if light else "#A8A29E"
    edge_font = "#442A17" if light else "#FAF5E9"
    amber_color = "#B45309" if light else "#FBBF24"

    recheck_edge_color = amber_color if recheck_count > 0 else edge_color
    recheck_font_color = amber_color if recheck_count > 0 else edge_font
    recheck_style = "bold" if recheck_count > 0 else "dashed"

    return f"""
    digraph LangGraphWorkflow {{
        rankdir=LR;
        bgcolor="transparent";
        pad="0.18";
        nodesep="0.55";
        ranksep="0.48";
        splines=true;
        node [
            shape=box,
            style="rounded,filled",
            fontname="Inter, Helvetica, Arial, sans-serif",
            fontsize=13,
            fontcolor="{node_font}",
            penwidth=2.0,
            margin="0.20,0.12"
        ];
        edge [
            color="{edge_color}",
            fontname="Inter, Helvetica, Arial, sans-serif",
            fontsize=11,
            fontcolor="{edge_font}",
            penwidth=1.6,
            arrowsize=0.8
        ];

        evidence [label=<<B>1. Evidence Processor</B><BR/>[{html.escape(str(ev_status))}]>, color="{ev_c}", fillcolor="{ev_bg}"];
        agent1 [label=<<B>2. Agent 1</B><BR/>Ingredient &amp; Recipe<BR/>[{html.escape(str(a1_status))}]>, color="{a1_c}", fillcolor="{a1_bg}"];
        agent2 [label=<<B>3. Agent 2</B><BR/>Production Risk<BR/>[{html.escape(str(a2_status))}]>, color="{a2_c}", fillcolor="{a2_bg}"];
        agent3 [label=<<B>4. Agent 3</B><BR/>Compliance Verifier<BR/>[{html.escape(str(a3_status))}]>, color="{a3_c}", fillcolor="{a3_bg}"];
        final [label=<<B>5. Final Report</B><BR/>[{html.escape(str(fin_status))}]>, color="{fn_c}", fillcolor="{fn_bg}"];
        human [label=<<B>6. Human QA Review</B><BR/>[REQUIRED]>, color="{qa_c}", fillcolor="{qa_bg}"];

        recheck [label=<<B>Targeted Recheck</B><BR/>(Count: {recheck_count})>, color="{rc_c}", fillcolor="{rc_bg}"];

        {{ rank=same; agent2; recheck; }}

        evidence -> agent1 [weight=10];
        agent1 -> agent2 [weight=10];
        agent2 -> agent3 [weight=10];
        agent3 -> final [label=" verified ", weight=10];
        final -> human [weight=10];

        agent3 -> recheck [label=" recheck? ", color="{recheck_edge_color}", fontcolor="{recheck_font_color}", style="{recheck_style}", constraint=false];
        recheck -> agent1 [label=" AGENT_1 ", color="{recheck_edge_color}", fontcolor="{recheck_font_color}", style="{recheck_style}", constraint=false];
        recheck -> agent2 [label=" AGENT_2 ", color="{recheck_edge_color}", fontcolor="{recheck_font_color}", style="{recheck_style}", constraint=false];
    }}
    """


def render_workflow_diagram(execution_log: list[dict], report: dict | None) -> None:
    """Render the interactive LangGraph workflow diagram with an accessible legend."""
    dot = build_langgraph_dot(execution_log, report)
    st.graphviz_chart(dot, use_container_width=True)
    render_html(
        """
        <div class="ag-legend" aria-label="Workflow status legend">
            <span style="font-weight:700; color:var(--ag-text-sec); text-transform:uppercase; font-size:0.7rem; letter-spacing:0.05em;">Legend</span>
            <span class="ag-legend-item"><span class="ag-legend-swatch" style="background:var(--ag-success-bg); color:var(--ag-success);"></span>Completed</span>
            <span class="ag-legend-item"><span class="ag-legend-swatch" style="background:var(--ag-warning-bg); color:var(--ag-warning);"></span>Recheck / Mandatory Human QA</span>
            <span class="ag-legend-item"><span class="ag-legend-swatch" style="background:var(--ag-critical-bg); color:var(--ag-critical);"></span>Failed</span>
            <span class="ag-legend-item"><span class="ag-legend-swatch" style="background:var(--ag-bg-card); color:var(--ag-border);"></span>Pending / Not Triggered</span>
            <span class="ag-legend-item" style="color:var(--ag-text-sec);">Solid arrow: primary flow &bull; Dashed arrow: conditional recheck</span>
        </div>
        """
    )


def render_agent_card(
    title: str,
    responsibility: str,
    agent_output: dict | None,
    validation: dict | None,
    duration_seconds: float | None = None,
) -> None:
    """Render a detailed, evidence-transparent AI agent status card."""
    exec_status = (agent_output or {}).get("execution_status", "NOT_STARTED")
    if exec_status == "SUCCESS":
        card_cls = "ag-node-card ag-node-card-completed"
        display_status = "COMPLETED"
    elif exec_status == "FAILED":
        card_cls = "ag-node-card ag-node-card-failed"
        display_status = "FAILED"
    else:
        card_cls = "ag-node-card ag-node-card-pending"
        display_status = exec_status

    val_status = (validation or {}).get("status", "NOT_VALIDATED")
    result = (agent_output or {}).get("result") or {}
    error_msg = (agent_output or {}).get("error")
    summary = result.get("summary") or (error_msg if error_msg else "Not available")

    dur_html = (
        f'<span class="ag-badge">[TIME] {duration_seconds:.3f}s</span>'
        if duration_seconds is not None
        else ""
    )

    render_html(
        f"""
        <div class="{card_cls}">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.4rem;">
                <div>
                    <div style="font-weight:700; font-size:0.96rem; color:var(--ag-text);">{html.escape(title)}</div>
                    <div style="font-size:0.78rem; color:var(--ag-text-muted);">{html.escape(responsibility)}</div>
                </div>
                <div style="display:flex; gap:0.35rem; flex-wrap:wrap;">
                    {status_badge_html(display_status)}
                    {status_badge_html(val_status)}
                    {dur_html}
                </div>
            </div>
            <div style="margin-top:0.65rem; font-size:0.84rem; color:var(--ag-text-sec); line-height:1.45;">
                {html.escape(summary)}
            </div>
        </div>
        """
    )
