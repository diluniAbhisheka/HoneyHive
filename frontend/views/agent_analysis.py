"""AI Agent Analysis & LangGraph Orchestration page."""

from __future__ import annotations

import html
import streamlit as st

from frontend.components.status_indicators import (
    render_empty_state,
    render_simulated_banner,
    status_badge_html,
)
from frontend.theme import render_html
from frontend.components.workflow_visualization import (
    render_agent_card,
    render_workflow_diagram,
)


def _find_duration(execution_log: list[dict], node_name: str) -> float | None:
    """Return measured duration_seconds only if recorded in execution_log."""
    for entry in reversed(execution_log or []):
        if entry.get("node") == node_name and "duration_seconds" in entry:
            try:
                return float(entry["duration_seconds"])
            except (TypeError, ValueError):
                return None
    return None


def _count_evidence_refs(obj) -> int:
    if isinstance(obj, dict):
        count = 1 if "source_id" in obj else 0
        for v in obj.values():
            count += _count_evidence_refs(v)
        return count
    if isinstance(obj, list):
        return sum(_count_evidence_refs(item) for item in obj)
    return 0


def render_agent_analysis() -> None:
    """Render the AI Agent Intelligence Workflow page."""
    st.title("AI Agent Intelligence Workflow")
    st.caption(
        "LangGraph multi-agent orchestration, independent verification, targeted recheck routing, "
        "and evidence validation status."
    )

    render_simulated_banner()

    result = st.session_state.get("assessment_result")
    if not result or not result.get("final_report"):
        render_empty_state(
            "No Workflow Execution Available",
            "Run a simulated assessment in New Assessment or load the DEV-001 fixture from Overview "
            "to inspect the multi-agent orchestration graph and agent outputs.",
        )
        return

    report = result["final_report"]
    execution_log = result.get("execution_log", [])

    # Top status summary bar
    wf_status = report.get("workflow_status", "UNKNOWN")
    ver_status = report.get("verification_status") or (
        "VERIFICATION_COMPLETED" if wf_status == "COMPLETED" else "FINAL_VERIFICATION_INCOMPLETE"
    )
    findings_status = report.get("findings_status") or (
        "VERIFIED_BY_AI" if wf_status == "COMPLETED" else "UNAVAILABLE"
    )
    ev_val_status = report.get("evidence_validation_status", "UNKNOWN")
    recheck_count = report.get("recheck_count", 0)

    render_html(
        f"""
        <div class="ag-card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.6rem;">
            <div>
                <strong>Case:</strong> {html.escape(str(report.get('case_id', 'UNASSIGNED')))} &bull;
                <strong>Findings Status:</strong> {html.escape(str(findings_status))} &bull;
                <strong>Rechecks Executed:</strong> {recheck_count}
            </div>
            <div style="display:flex; gap:0.45rem; flex-wrap:wrap;">
                {status_badge_html(wf_status)}
                {status_badge_html(ver_status)}
                {status_badge_html(ev_val_status)}
            </div>
        </div>
        """
    )

    if wf_status == "FAILED" or ver_status == "FINAL_VERIFICATION_INCOMPLETE":
        st.error(
            "Incomplete Verification: One or more workflow stages failed. "
            "Do not treat preliminary or partial findings as verified."
        )
        for err in report.get("errors", []):
            st.warning(f"Recorded error: {err}")

    st.markdown("### LangGraph Orchestration Flow")
    render_workflow_diagram(execution_log, report)

    # Recheck & Execution Timeline
    recheck_entries = [e for e in execution_log if e.get("node") == "prepare_recheck"]
    if recheck_entries:
        st.markdown("### Targeted Recheck Decisions")
        for rec in recheck_entries:
            st.warning(
                f"Recheck routed to `{rec.get('target')}` (Requested: {', '.join(rec.get('requested_agents', []))})"
            )
            for req in rec.get("requests", []):
                st.markdown(
                    f"- **Target:** `{req.get('target_agent')}` — **Reason:** {req.get('reason')} "
                    f"(Sources: `{', '.join(req.get('relevant_source_ids', []))}`)"
                )

    st.markdown("### Agent Execution & Verification Cards")
    val_reports = report.get("validation_reports", {})

    agents_meta = [
        (
            "Agent 1: Ingredient & Recipe Intelligence",
            "Analyzes supplier specifications, ingredient composition, confirmed/precautionary allergens, and recipe impacts.",
            report.get("agent1_output"),
            val_reports.get("AGENT_1"),
            "agent1",
        ),
        (
            "Agent 2: Production Risk Intelligence",
            "Evaluates shared production lines, cross-contact exposure for co-manufactured products, and cleaning evidence adequacy.",
            report.get("agent2_output"),
            val_reports.get("AGENT_2"),
            "agent2",
        ),
        (
            "Agent 3: Independent Compliance Verifier",
            "Independently audits Agent 1 & Agent 2 findings against evidence, verifies draft labels, and requests targeted rechecks.",
            report.get("agent3_output"),
            val_reports.get("AGENT_3"),
            "agent3",
        ),
    ]

    for title, resp, output, validation, node_key in agents_meta:
        render_agent_card(
            title=title,
            responsibility=resp,
            agent_output=output,
            validation=validation,
            duration_seconds=_find_duration(execution_log, node_key),
        )

        res = (output or {}).get("result") or {}
        ref_count = _count_evidence_refs(res)
        missing_ev = res.get("missing_evidence", [])
        uncertainties = res.get("uncertainties", [])
        val_issues = (validation or {}).get("reference_validation", {}).get("issues", [])

        with st.expander(
            f"Detailed Findings & Validation — {title} ({ref_count} evidence refs)"
        ):
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Missing Information / Evidence Gaps**")
                if missing_ev:
                    for m in missing_ev:
                        st.markdown(f"- {m}")
                else:
                    st.caption("None reported.")

                st.markdown("**Uncertainties**")
                if uncertainties:
                    for u in uncertainties:
                        st.markdown(f"- {u}")
                else:
                    st.caption("None reported.")

            with c2:
                st.markdown("**Validation Status & Issues**")
                st.write(f"Validation Status: `{(validation or {}).get('status', 'NOT_VALIDATED')}`")
                if val_issues:
                    for iss in val_issues:
                        st.error(str(iss))
                else:
                    st.caption("No reference validation issues reported.")

            if node_key == "agent3" and res.get("agent_finding_verifications"):
                st.markdown("**Independent Verification of Agent 1 & Agent 2 Findings**")
                for fv in res["agent_finding_verifications"]:
                    v_stat = fv.get("verification_status", "UNKNOWN")
                    badge = status_badge_html(v_stat)
                    render_html(
                        f"""
                        <div class="ag-card-elevated">
                            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
                                <strong>{html.escape(fv.get('source_agent', ''))}: {html.escape(fv.get('finding', ''))}</strong>
                                {badge}
                            </div>
                            <div style="font-size:0.82rem; color:var(--ag-text-sec); margin-top:0.3rem;">
                                {html.escape(fv.get('explanation', ''))}
                            </div>
                        </div>
                        """
                    )

            st.markdown("**Raw Structured Output (JSON)**")
            st.json(output or {})
