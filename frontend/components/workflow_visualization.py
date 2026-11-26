"""LangGraph multi-agent orchestration visualization component."""

from __future__ import annotations

import html
import streamlit as st
from frontend.theme import theme_dot

from frontend.components.status_indicators import status_badge_html
from frontend.theme import render_html


def _node_colors(status: str) -> tuple[str, str]:
    """Return (border_color, fill_color) for a workflow node status."""
    mapping = {
        "SUCCESS": ("#34D399", "#132928"),
        "COMPLETED": ("#34D399", "#132928"),
        "FAILED": ("#F87171", "#2B161B"),
        "RECHECK_REQUESTED": ("#FBBF24", "#2B2314"),
        "INCOMPLETE_VERIFICATION": ("#FBBF24", "#2B2314"),
        "RUNNING": ("#38BDF8", "#132338"),
    }
    return mapping.get(status, ("#64748B", "#131E30"))


def build_langgraph_dot(execution_log: list[dict], report: dict | None) -> str:
    """Build a Graphviz DOT diagram matching workflow/graph.py."""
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

    ev_c, ev_bg = _node_colors(ev_status)
    a1_c, a1_bg = _node_colors(a1_status)
    a2_c, a2_bg = _node_colors(a2_status)
    a3_c, a3_bg = _node_colors(a3_status)
    rc_c, rc_bg = _node_colors(rec_status)
    fn_c, fn_bg = _node_colors(fin_status)

    recheck_edge_color = "#FBBF24" if recheck_count > 0 else "#475569"
    recheck_style = "bold" if recheck_count > 0 else "dashed"

    return f"""
    digraph LangGraphWorkflow {{
        rankdir=LR;
        bgcolor="#0B1120";
        pad="0.25";
        nodesep="0.45";
        ranksep="0.55";
        node [shape=box, style="rounded,filled", fontname="Inter, Arial", fontsize=11, fontcolor="#F1F5F9", penwidth=1.8, margin="0.16,0.10"];
        edge [color="#64748B", fontname="Inter, Arial", fontsize=9, fontcolor="#94A3B8", penwidth=1.4];

        evidence [label="1. Evidence\\nProcessor\\n[{ev_status}]", color="{ev_c}", fillcolor="{ev_bg}"];
        agent1 [label="2. Agent 1\\nIngredient & Recipe\\n[{a1_status}]", color="{a1_c}", fillcolor="{a1_bg}"];
        agent2 [label="3. Agent 2\\nProduction Risk\\n[{a2_status}]", color="{a2_c}", fillcolor="{a2_bg}"];
        agent3 [label="4. Agent 3\\nCompliance Verifier\\n[{a3_status}]", color="{a3_c}", fillcolor="{a3_bg}"];
        recheck [label="Targeted Recheck\\n(Count: {recheck_count})", color="{rc_c}", fillcolor="{rc_bg}"];
        final [label="5. Final Report\\n[{fin_status}]", color="{fn_c}", fillcolor="{fn_bg}"];
        human [label="6. Mandatory\\nHuman QA Review", color="#2DD4BF", fillcolor="#112A2E"];

        evidence -> agent1;
        agent1 -> agent2;
        agent2 -> agent3;
        agent3 -> final [label="verified"];
        agent3 -> recheck [label="recheck?", color="{recheck_edge_color}", style="{recheck_style}"];
        recheck -> agent1 [label="AGENT_1", color="{recheck_edge_color}", style="{recheck_style}"];
        recheck -> agent2 [label="AGENT_2", color="{recheck_edge_color}", style="{recheck_style}"];
        final -> human;
    }}
    """


def render_workflow_diagram(execution_log: list[dict], report: dict | None) -> None:
    """Render the interactive LangGraph workflow diagram."""
    dot = build_langgraph_dot(execution_log, report)
    st.graphviz_chart(theme_dot(dot), use_container_width=True)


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
