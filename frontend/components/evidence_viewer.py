"""Evidence extraction and transparency viewer component."""

from __future__ import annotations

import html
import streamlit as st

from frontend.components.status_indicators import status_badge_html
from frontend.theme import render_html


def collect_evidence_rows(result: dict) -> list[dict]:
    """Extract all evidence references from Agent 1, 2, 3 outputs and cross-check source_index."""
    report = result.get("final_report") or {}
    source_index = result.get("source_index") or {}
    rows: list[dict] = []

    def add_refs(
        refs: list[dict],
        agent: str,
        finding: str,
        product_id: str = "N/A",
    ) -> None:
        for ref in refs or []:
            sid = ref.get("source_id", "UNKNOWN")
            src_meta = source_index.get(sid)
            is_registered = src_meta is not None
            if isinstance(src_meta, dict):
                source_type = src_meta.get("source_type", "unknown")
                doc_name = (
                    src_meta.get("document_id")
                    or src_meta.get("name")
                    or sid
                )
                meta_obj = src_meta
            elif is_registered:
                source_type = "registered_text"
                doc_name = sid
                meta_obj = {"source_id": sid, "content": src_meta}
            else:
                source_type = "unregistered"
                doc_name = sid
                meta_obj = {}
            rows.append(
                {
                    "source_id": sid,
                    "document_name": doc_name,
                    "source_type": source_type,
                    "excerpt": ref.get("excerpt") or "Not available",
                    "finding": finding,
                    "agent": agent,
                    "product_id": product_id,
                    "validation_status": "SUPPORTED" if is_registered else "UNSUPPORTED",
                    "record_meta": meta_obj,
                }
            )

    a1 = (report.get("agent1_output") or {}).get("result") or {}
    for spec in a1.get("specification_analyses", []):
        for alg in spec.get("allergens", []):
            add_refs(
                alg.get("evidence", []),
                "Agent 1",
                f"Spec {spec.get('document_id')} - {alg.get('allergen_name')} ({alg.get('status')})",
            )
    for prod in a1.get("affected_products", []):
        add_refs(
            prod.get("evidence", []),
            "Agent 1",
            f"Product impact: {prod.get('product_name', prod.get('product_id'))}",
            prod.get("product_id", "N/A"),
        )

    a2 = (report.get("agent2_output") or {}).get("result") or {}
    for imp in a2.get("production_line_impacts", []):
        add_refs(
            imp.get("evidence", []),
            "Agent 2",
            f"Line impact: {imp.get('production_line_id')}",
        )
    for risk in a2.get("cross_contact_risks", []):
        add_refs(
            risk.get("evidence", []),
            "Agent 2",
            f"Cross-contact ({risk.get('risk_level')}): {risk.get('potentially_affected_product_id')}",
            risk.get("potentially_affected_product_id", "N/A"),
        )
    for cln in a2.get("cleaning_assessments", []):
        add_refs(
            cln.get("evidence", []),
            "Agent 2",
            f"Cleaning {cln.get('cleaning_record_id')} ({cln.get('evidence_adequacy')})",
        )

    a3 = (report.get("agent3_output") or {}).get("result") or {}
    for lv in a3.get("label_verifications", []):
        add_refs(
            lv.get("evidence", []),
            "Agent 3",
            f"Label verification ({lv.get('verification_status')}): {lv.get('label_id')}",
            lv.get("product_id", "N/A"),
        )
    for ld in a3.get("label_discrepancies", []):
        add_refs(
            ld.get("evidence", []),
            "Agent 3",
            f"Label discrepancy ({ld.get('discrepancy_type')}): {ld.get('label_id')}",
            ld.get("product_id", "N/A"),
        )
    for fv in a3.get("agent_finding_verifications", []):
        add_refs(
            fv.get("evidence", []),
            "Agent 3",
            f"Verifier check ({fv.get('verification_status')}): {fv.get('finding')}",
        )

    return rows


def render_evidence_cards(rows: list[dict]) -> None:
    """Render filtered evidence reference cards."""
    if not rows:
        st.info("No evidence references match the selected filters.")
        return

    for idx, row in enumerate(rows):
        badge = status_badge_html(row["validation_status"])
        render_html(
            f"""
            <div class="ag-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">
                    <div>
                        <span class="ag-badge ag-badge-blue">{html.escape(row['agent'])}</span>
                        <span class="ag-badge">{html.escape(row['source_id'])}</span>
                        <span class="ag-badge ag-badge-muted">{html.escape(row['source_type'])}</span>
                        <span class="ag-badge">{html.escape(row['product_id'])}</span>
                    </div>
                    {badge}
                </div>
                <div style="font-weight:600; font-size:0.88rem; color:var(--ag-text); margin-top:0.5rem;">
                    {html.escape(row['finding'])}
                </div>
                <div class="ag-excerpt">{html.escape(row['excerpt'])}</div>
            </div>
            """
        )
        with st.expander(f"Source Metadata & Raw Record — {row['source_id']} (#{idx + 1})"):
            if row["record_meta"]:
                st.json(row["record_meta"])
            else:
                st.warning("Source ID is not present in the registered source_index.")
