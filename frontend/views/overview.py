"""Overview dashboard page for HoneyHive."""

from __future__ import annotations

import html
import streamlit as st

from frontend.components.metric_cards import render_metric_row
from frontend.components.status_indicators import (
    render_empty_state,
    render_safety_notice,
    render_simulated_banner,
    status_badge_html,
)
from frontend.theme import render_html


def _extract_overview_metrics(result: dict | None) -> dict:
    """Compute overview KPIs strictly from active assessment data."""
    if not result or not result.get("final_report"):
        return {
            "affected_products": 0,
            "confirmed_allergens": 0,
            "precautionary_allergens": 0,
            "label_discrepancies": 0,
            "cross_contact_risks": 0,
            "unresolved_findings": 0,
        }

    report = result["final_report"]
    a1 = (report.get("agent1_output") or {}).get("result") or {}
    a2 = (report.get("agent2_output") or {}).get("result") or {}
    a3 = (report.get("agent3_output") or {}).get("result") or {}

    affected = a1.get("affected_products", [])
    confirmed_ids = set()
    precautionary_ids = set()
    for prod in affected:
        confirmed_ids.update(prod.get("confirmed_allergen_ids", []))
        precautionary_ids.update(prod.get("precautionary_allergen_ids", []))

    discrepancies = report.get("label_discrepancies", [])
    cc_risks = a2.get("cross_contact_risks", [])
    unresolved = (
        len(report.get("unresolved_validation_issues", []))
        + len(report.get("unresolved_recheck_requests", []))
        + len(report.get("missing_evidence", []))
        + len(a3.get("additional_findings", []))
    )

    return {
        "affected_products": len(affected),
        "confirmed_allergens": len(confirmed_ids),
        "precautionary_allergens": len(precautionary_ids),
        "label_discrepancies": len(discrepancies),
        "cross_contact_risks": len(cc_risks),
        "unresolved_findings": unresolved,
    }


def render_overview() -> None:
    """Render the executive Overview dashboard."""
    st.title("HoneyHive Operations Overview")
    st.caption(
        "Intelligent Food Quality Assurance — Every ingredient matters. Every finding verified. "
        "Multi-agent allergen verification control centre for change management, label compliance, "
        "and shared-line cross-contact risk assessment."
    )

    render_simulated_banner()

    result = st.session_state.get("assessment_result")
    assessment = st.session_state.get("active_assessment")
    qa_decision = st.session_state.get("qa_review", {}).get("decision", "Review pending")

    # Quick Action Bar
    c1, c2, c3 = st.columns([1.4, 1.5, 3.1], vertical_alignment="center")
    with c1:
        if st.button(
            "Start New Assessment",
            key="ov_start_new",
            type="primary",
            icon=":material/add_circle:",
            use_container_width=True,
        ):
            st.session_state["current_page"] = "New Assessment"
            st.rerun()
    with c2:
        if result and result.get("final_report"):
            if st.button(
                "View Latest Results",
                key="ov_view_results",
                icon=":material/account_tree:",
                use_container_width=True,
            ):
                st.session_state["current_page"] = "AI Agent Analysis"
                st.rerun()
        else:
            if st.button(
                "Load DEV-001 Fixture",
                key="ov_load_dev001",
                icon=":material/play_arrow:",
                use_container_width=True,
            ):
                from frontend.services.mock_service import (
                    get_default_dev001_case,
                    run_simulated_assessment,
                )

                case = get_default_dev001_case()
                st.session_state["active_assessment"] = case
                st.session_state["assessment_result"] = run_simulated_assessment(case, "DEV-001")
                st.rerun()
    with c3:
        if result and result.get("final_report"):
            rep = result["final_report"]
            wf_badge = status_badge_html(rep.get("workflow_status"))
            oa_badge = status_badge_html(rep.get("overall_assessment"))
            render_html(
                f'<div style="display:flex; gap:0.5rem; justify-content:flex-end; flex-wrap:wrap;">'
                f'{wf_badge}{oa_badge}</div>'
            )

    metrics = _extract_overview_metrics(result)

    render_metric_row(
        [
            {
                "label": "Affected Products",
                "value": metrics["affected_products"],
                "footnote": "Direct recipe impact",
                "tone": "blue" if metrics["affected_products"] else "default",
            },
            {
                "label": "Confirmed Allergens",
                "value": metrics["confirmed_allergens"],
                "footnote": "Verified ingredient allergens",
                "tone": "teal" if metrics["confirmed_allergens"] else "default",
            },
            {
                "label": "Precautionary Allergens",
                "value": metrics["precautionary_allergens"],
                "footnote": "Kept separate from confirmed",
                "tone": "blue" if metrics["precautionary_allergens"] else "default",
            },
            {
                "label": "Label Discrepancies",
                "value": metrics["label_discrepancies"],
                "footnote": "Missing or unsupported claims",
                "tone": "critical" if metrics["label_discrepancies"] else "success",
            },
        ]
    )

    render_html("<div style='height:0.6rem'></div>")

    render_metric_row(
        [
            {
                "label": "Cross-Contact Risks",
                "value": metrics["cross_contact_risks"],
                "footnote": "Shared production line exposure",
                "tone": "warning" if metrics["cross_contact_risks"] else "default",
            },
            {
                "label": "Unresolved Findings",
                "value": metrics["unresolved_findings"],
                "footnote": "Gaps, rechecks, validation issues",
                "tone": "warning" if metrics["unresolved_findings"] else "success",
            },
            {
                "label": "Human QA Status",
                "value": qa_decision,
                "footnote": "Mandatory human sign-off",
                "tone": "teal" if qa_decision == "Review recorded" else "warning",
            },
        ]
    )

    render_safety_notice()

    if not result or not result.get("final_report"):
        render_empty_state(
            "No Active Assessment Loaded",
            "Start a new allergen verification assessment using the step-by-step wizard, "
            "or load the DEV-001 simulated fixture to inspect the multi-agent workflow, "
            "label discrepancies, and shared-line cross-contact network.",
        )
        return

    report = result["final_report"]
    a1 = (report.get("agent1_output") or {}).get("result") or {}
    a2 = (report.get("agent2_output") or {}).get("result") or {}
    a3 = (report.get("agent3_output") or {}).get("result") or {}

    col_left, col_right = st.columns([1.15, 1])

    with col_left:
        st.markdown("### Multi-Agent Workflow Summary")
        nodes = [
            ("Evidence Processor", "evidence_processor", "Structured case evidence & source index"),
            ("Agent 1: Ingredient & Recipe Intelligence", "agent1", a1.get("summary", "Not available")),
            ("Agent 2: Production Risk Intelligence", "agent2", a2.get("summary", "Not available")),
            ("Agent 3: Independent Compliance Verifier", "agent3", a3.get("summary", "Not available")),
        ]
        log_map = {entry.get("node"): entry.get("status") for entry in result.get("execution_log", [])}
        for title, node_key, summary in nodes:
            node_status = log_map.get(node_key, "NOT_STARTED")
            badge = status_badge_html(node_status)
            short_summary = summary if len(summary) <= 180 else summary[:177] + "..."
            render_html(
                f"""
                <div class="ag-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
                        <div class="ag-card-title" style="margin:0;">{html.escape(title)}</div>
                        {badge}
                    </div>
                    <div class="ag-card-sub" style="margin-top:0.35rem;">{html.escape(short_summary)}</div>
                </div>
                """
            )

    with col_right:
        st.markdown("### Recent Assessment & Next Actions")
        case_id = report.get("case_id", "UNASSIGNED")
        trigger = report.get("trigger_type", "unknown")
        render_html(
            f"""
            <div class="ag-card">
                <div class="ag-card-title">Active Assessment: {html.escape(str(case_id))}</div>
                <div class="ag-card-sub">
                    Trigger: <strong>{html.escape(str(trigger))}</strong> &bull;
                    Evidence Validation: <strong>{html.escape(str(report.get('evidence_validation_status', 'N/A')))}</strong> &bull;
                    Rechecks: <strong>{html.escape(str(report.get('recheck_count', 0)))}</strong>
                </div>
            </div>
            """
        )

        actions = report.get("recommended_actions", [])
        st.markdown("**Recommended Next Actions**")
        if actions:
            for act in actions:
                st.markdown(f"- {act}")
        else:
            st.info("No recommended actions recorded for this assessment.")

        st.markdown("**Human Review Notification**")
        if qa_decision == "Review pending":
            st.warning(
                "Human QA review is required before any label update or production decision."
            )
            if st.button("Open Human QA Review", key="ov_open_qa", icon=":material/verified_user:"):
                st.session_state["current_page"] = "Human QA Review"
                st.rerun()
        else:
            st.success(f"Human QA decision recorded: {qa_decision}")
