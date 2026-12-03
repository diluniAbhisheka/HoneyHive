"""Human QA Review workspace page."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
import streamlit as st

from frontend.components.status_indicators import (
    render_empty_state,
    render_safety_notice,
    render_simulated_banner,
    status_badge_html,
)
from frontend.theme import render_html

QA_DECISIONS = [
    "Review pending",
    "Further investigation required",
    "Corrections requested",
    "Review recorded",
]


def _build_export_record(report: dict, qa_state: dict) -> dict:
    a2_res = (
        (report.get("agent2_output") or {}).get("result")
        or {}
    )
    return {
        "application": "HoneyHive",
        "case_id": report.get("case_id", "UNASSIGNED"),
        "trigger_type": report.get("trigger_type", "unknown"),
        "workflow_status": report.get("workflow_status"),
        "overall_assessment": report.get("overall_assessment"),
        "verification_status": report.get("verification_status"),
        "findings_status": report.get("findings_status"),
        "evidence_validation_status": report.get(
            "evidence_validation_status"
        ),
        "review_status": "HUMAN_REVIEW_REQUIRED",
        "production_release_authorized": False,
        "reviewer_name": qa_state.get("reviewer_name", ""),
        "decision": qa_state.get("decision", "Review pending"),
        "comments": qa_state.get("comments", ""),
        "reviewed_at": qa_state.get("timestamp", ""),
        "storage_mode": "SESSION_STATE_ONLY",
        "label_discrepancies_count": len(
            report.get("label_discrepancies") or []
        ),
        "label_discrepancies": (
            report.get("label_discrepancies") or []
        ),
        "cross_contact_risks": (
            a2_res.get("cross_contact_risks") or []
        ),
        "cleaning_assessments": (
            a2_res.get("cleaning_assessments") or []
        ),
        "recheck_count": report.get("recheck_count", 0),
        "missing_evidence": (
            report.get("missing_evidence") or []
        ),
        "uncertainties": (
            report.get("uncertainties") or []
        ),
        "unresolved_validation_issues": (
            report.get("unresolved_validation_issues") or []
        ),
        "unresolved_recheck_requests": (
            report.get("unresolved_recheck_requests") or []
        ),
        "recommended_actions": (
            report.get("recommended_actions") or []
        ),
    }


def _record_to_csv(record: dict) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=list(record.keys()),
    )
    writer.writeheader()
    flat = {}
    for key, value in record.items():
        if isinstance(value, (list, dict)):
            flat[key] = json.dumps(
                value,
                ensure_ascii=False,
            )
        elif isinstance(value, str):
            # Reduce spreadsheet formula injection risk.
            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ) or value.startswith(("\t", "\r", "\n")):
                flat[key] = "'" + value
            else:
                flat[key] = value
        else:
            flat[key] = value
    writer.writerow(flat)
    return buf.getvalue()


def render_qa_review() -> None:
    """Render the mandatory Human QA Review interface."""
    st.title("Human Quality Assurance Review")
    st.caption(
        "Mandatory human QA sign-off workspace. Review records are stored in session state only "
        "and can be exported as JSON or CSV."
    )

    render_simulated_banner()
    render_safety_notice()

    result = st.session_state.get("assessment_result")
    if not result or not result.get("final_report"):
        render_empty_state(
            "No Assessment Pending QA Review",
            "Run a live or simulated assessment with an available "
            "final report before recording a QA review.",
        )
        return

    report = result["final_report"]
    a2_res = (report.get("agent2_output") or {}).get("result") or {}
    qa_state = st.session_state.setdefault(
        "qa_review",
        {
            "decision": "Review pending",
            "reviewer_name": "",
            "comments": "",
            "timestamp": "",
        },
    )

    # Summary & Findings Review
    c_left, c_right = st.columns([1.1, 1])
    with c_left:
        st.markdown("### Assessment & Critical Findings Summary")
        st.write(f"- **Case ID:** `{report.get('case_id')}`")
        st.write(f"- **Workflow Status:** `{report.get('workflow_status')}`")
        st.write(f"- **Overall AI Assessment:** `{report.get('overall_assessment')}`")
        st.write(f"- **Evidence Validation:** `{report.get('evidence_validation_status')}`")
        st.write(f"- **Production Release Authorized:** `False` (Manual QA governance required)")

        st.markdown("**Label Discrepancies**")
        discs = report.get("label_discrepancies", [])
        if discs:
            for d in discs:
                st.error(f"[{d.get('priority')}] {d.get('product_id')} ({d.get('label_id')}): {d.get('explanation')}")
        else:
            st.caption("No label discrepancies reported.")

        st.markdown("**Production Cross-Contact Risks**")
        risks = a2_res.get("cross_contact_risks", [])
        if risks:
            for r in risks:
                st.warning(
                    f"[{r.get('risk_level')}] {r.get('production_line_id')} -> "
                    f"{r.get('potentially_affected_product_id')} ({r.get('allergen_name')}): {r.get('explanation')}"
                )
        else:
            st.caption("No production cross-contact risks reported.")

        st.markdown("**Evidence Gaps & Unresolved Issues**")
        gaps = report.get("missing_evidence") or []
        uncertainties = (
            report.get("uncertainties") or []
        )
        validation_issues = (
            report.get("unresolved_validation_issues") or []
        )
        recheck_requests = (
            report.get("unresolved_recheck_requests") or []
        )

        st.markdown("**Missing Evidence**")
        if gaps:
            for gap in gaps:
                st.info(str(gap))
        else:
            st.caption("No missing evidence gaps reported.")

        st.markdown("**Uncertainties & Conflicting Evidence**")
        if uncertainties:
            for uncertainty in uncertainties:
                st.warning(str(uncertainty))
        else:
            st.caption("No additional uncertainties reported.")

        st.markdown("**Unresolved Evidence Validation Issues**")
        if validation_issues:
            for issue in validation_issues:
                if isinstance(issue, dict):
                    st.warning(
                        f"{issue.get('agent', 'AGENT')}: "
                        f"{issue.get('status', 'REVIEW_REQUIRED')}"
                    )
                else:
                    st.warning(str(issue))
        else:
            st.caption("No unresolved validation issues reported.")

        st.markdown("**Unresolved Recheck Requests**")
        if recheck_requests:
            for req in recheck_requests:
                if isinstance(req, dict):
                    st.warning(
                        f"{req.get('target_agent', 'AGENT')}: "
                        f"{req.get('reason') or req.get('instruction') or json.dumps(req, ensure_ascii=False)}"
                    )
                else:
                    st.warning(str(req))
        else:
            st.caption("No unresolved recheck requests.")

    with c_right:
        st.markdown("### Record QA Decision")
        render_html(
            f'<div style="margin-bottom:0.5rem;">Current Status: {status_badge_html(qa_state.get("decision", "Review pending"))}</div>'
        )
        st.info(
            "Storage Notice: QA review records are stored in Streamlit session state only "
            "(not persisted to a database). Export JSON/CSV to retain a permanent audit copy."
        )

        with st.form("qa_review_form"):
            reviewer_name = st.text_input(
                "Reviewer Name *",
                value=qa_state.get("reviewer_name", ""),
                placeholder="e.g., S. Perera (Lead QA Officer)",
            )
            decision = st.selectbox(
                "Review Decision *",
                options=QA_DECISIONS,
                index=QA_DECISIONS.index(qa_state.get("decision", "Review pending"))
                if qa_state.get("decision") in QA_DECISIONS
                else 0,
            )
            comments = st.text_area(
                "Reviewer Comments & Rationale *",
                value=qa_state.get("comments", ""),
                height=120,
                placeholder="Document verification notes, required label corrections, or cleaning validation follow-ups...",
            )
            submitted = st.form_submit_button("Save QA Review Record", type="primary", use_container_width=True)

        if submitted:
            errors = []
            if not reviewer_name.strip():
                errors.append("Reviewer Name is required.")
            if decision != "Review pending" and not comments.strip():
                errors.append("Reviewer Comments are required when recording a QA decision.")
            if errors:
                for e in errors:
                    st.error(e)
            else:
                ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                st.session_state["qa_review"] = {
                    "reviewer_name": reviewer_name.strip(),
                    "decision": decision,
                    "comments": comments.strip(),
                    "timestamp": ts,
                }
                st.success(f"QA review recorded at {ts} (stored in session state).")
                st.rerun()

        if qa_state.get("timestamp"):
            st.caption(f"Last recorded: {qa_state['timestamp']} by {qa_state['reviewer_name']}")

        st.markdown("### Export QA Audit Record")
        st.warning(
            "This system does not authorize production release. "
            "All findings require manual QA governance."
        )
        export_obj = _build_export_record(report, st.session_state["qa_review"])
        e1, e2 = st.columns(2)
        with e1:
            st.download_button(
                "Export JSON",
                data=json.dumps(export_obj, indent=2),
                file_name=f"honeyhive_{export_obj['case_id']}_qa_review.json",
                mime="application/json",
                use_container_width=True,
            )
        with e2:
            st.download_button(
                "Export CSV",
                data=_record_to_csv(export_obj),
                file_name=f"honeyhive_{export_obj['case_id']}_qa_review.csv",
                mime="text/csv",
                use_container_width=True,
            )
