"""Production cross-contact risk network visualization and filterable risk table."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from frontend.theme import theme_dot


def build_exposure_network_dot(
    case: dict,
    agent2_result: dict,
    product_map: dict,
    line_map: dict,
    allergen_map: dict,
) -> str:
    """Build a Graphviz DOT graph showing Ingredient -> Product -> Line -> Exposed Products & Cleaning."""
    lines_dot = [
        "digraph ProductionExposure {",
        '  rankdir=LR;',
        '  bgcolor="#0B1120";',
        '  pad="0.25";',
        '  nodesep="0.4";',
        '  ranksep="0.65";',
        '  node [shape=box, style="rounded,filled", fontname="Inter, Arial", fontsize=10, fontcolor="#F1F5F9", penwidth=1.6];',
        '  edge [color="#64748B", fontname="Inter, Arial", fontsize=9, fontcolor="#CBD5E1"];',
    ]

    ing_id = (case or {}).get("ingredient_id")
    if ing_id:
        lines_dot.append(
            f'  "{ing_id}" [label="Changed Ingredient\\n{ing_id}", color="#38BDF8", fillcolor="#132338"];'
        )

    line_impacts = agent2_result.get("production_line_impacts", [])
    cleaning_list = agent2_result.get("cleaning_assessments", [])
    risks = agent2_result.get("cross_contact_risks", [])

    for impact in line_impacts:
        lid = impact.get("production_line_id", "LINE")
        lname = impact.get("production_line_name") or line_map.get(lid, {}).get("name", lid)
        new_algs = [
            allergen_map.get(a, {}).get("name", a)
            for a in impact.get("newly_introduced_allergen_ids", [])
        ]
        alg_label = ", ".join(new_algs) if new_algs else "No new allergen"

        lines_dot.append(
            f'  "{lid}" [label="Production Line\\n{lid}: {lname}\\nNew: {alg_label}", '
            f'color="#2DD4BF", fillcolor="#112A2E"];'
        )

        for apid in impact.get("affected_product_ids", []):
            apname = product_map.get(apid, {}).get("product_name", apid)
            lines_dot.append(
                f'  "{apid}" [label="Affected Product\\n{apid}: {apname}", color="#2DD4BF", fillcolor="#132928"];'
            )
            if ing_id:
                lines_dot.append(f'  "{ing_id}" -> "{apid}" [label="recipe"];')
            lines_dot.append(f'  "{apid}" -> "{lid}" [label="manufactured on"];')

        for epid in impact.get("potentially_exposed_product_ids", []):
            epname = product_map.get(epid, {}).get("product_name", epid)
            # Determine highest risk level for this exposed product
            matching_risks = [r for r in risks if r.get("potentially_affected_product_id") == epid]
            risk_lvl = matching_risks[0].get("risk_level", "UNKNOWN") if matching_risks else "UNKNOWN"
            node_color = "#F87171" if risk_lvl == "HIGH" else ("#FBBF24" if risk_lvl in ("MEDIUM", "UNKNOWN") else "#34D399")
            fill_color = "#2B161B" if risk_lvl == "HIGH" else ("#2B2314" if risk_lvl in ("MEDIUM", "UNKNOWN") else "#132928")
            lines_dot.append(
                f'  "{epid}" [label="Potentially Exposed\\n{epid}: {epname}\\nRisk: {risk_lvl}", '
                f'color="{node_color}", fillcolor="{fill_color}"];'
            )
            lines_dot.append(
                f'  "{lid}" -> "{epid}" [label="potential cross-contact", color="{node_color}", style="dashed"];'
            )

    for cln in cleaning_list:
        cid = cln.get("cleaning_record_id", "CLN")
        lid = cln.get("production_line_id", "LINE")
        adequacy = cln.get("evidence_adequacy", "UNKNOWN")
        rec_stat = cln.get("recorded_status", "N/A")
        c_color = "#34D399" if adequacy == "ADEQUATE" else "#FBBF24"
        lines_dot.append(
            f'  "{cid}" [label="Cleaning {cid}\\nStatus: {rec_stat} | Adequacy: {adequacy}", '
            f'color="{c_color}", fillcolor="#1E293B"];'
        )
        lines_dot.append(f'  "{cid}" -> "{lid}" [label="cleaning control", style="dotted", color="{c_color}"];')

    lines_dot.append("}")
    return theme_dot("\n".join(lines_dot))


def render_cross_contact_network(
    case: dict,
    agent2_result: dict,
    product_map: dict,
    line_map: dict,
    allergen_map: dict,
) -> None:
    """Render the production exposure network graph and filterable risk table."""
    line_impacts = agent2_result.get("production_line_impacts", [])
    risks = agent2_result.get("cross_contact_risks", [])
    cleaning = agent2_result.get("cleaning_assessments", [])
    actions = agent2_result.get("recommended_actions", [])

    if not line_impacts and not risks:
        st.info("No production line impacts or potential cross-contact risks reported.")
        return

    st.caption(
        "Potential cross-contact exposure indicates shared-line risk requiring QA verification — "
        "it does not represent confirmed product contamination."
    )

    dot = build_exposure_network_dot(case, agent2_result, product_map, line_map, allergen_map)
    st.graphviz_chart(dot, use_container_width=True)

    # Cleaning summary map per line
    cleaning_by_line: dict[str, list[str]] = {}
    for c in cleaning:
        lid = c.get("production_line_id", "")
        cleaning_by_line.setdefault(lid, []).append(
            f"{c.get('cleaning_record_id')}: {c.get('recorded_status')} ({c.get('evidence_adequacy')})"
        )

    rows = []
    for r in risks:
        lid = r.get("production_line_id", "N/A")
        spid = r.get("source_product_id") or "N/A"
        epid = r.get("potentially_affected_product_id", "N/A")
        alg_id = r.get("allergen_id", "")
        alg_name = r.get("allergen_name") or allergen_map.get(alg_id, {}).get("name", alg_id)
        refs = ", ".join(ev.get("source_id", "") for ev in r.get("evidence", [])) or "Not available"
        rows.append(
            {
                "Production Line": f"{lid} ({line_map.get(lid, {}).get('name', lid)})",
                "Source Product": f"{spid} ({product_map.get(spid, {}).get('product_name', spid)})",
                "Potentially Exposed Product": f"{epid} ({product_map.get(epid, {}).get('product_name', epid)})",
                "Allergen": f"{alg_name} ({alg_id})",
                "Cleaning Evidence": "; ".join(cleaning_by_line.get(lid, ["Not available"])),
                "Risk Classification": r.get("risk_level", "UNKNOWN"),
                "Risk Explanation": r.get("explanation", "Not available"),
                "Evidence Reference": refs,
                "Recommended Action": actions[0] if actions else "Human QA review required",
            }
        )

    if not rows:
        return

    df = pd.DataFrame(rows)
    st.markdown("### Filterable Cross-Contact Risk Register")
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        sel_prod = st.multiselect(
            "Filter by Exposed Product",
            options=sorted(df["Potentially Exposed Product"].unique()),
            key="cc_flt_prod",
        )
    with f2:
        sel_line = st.multiselect(
            "Filter by Production Line",
            options=sorted(df["Production Line"].unique()),
            key="cc_flt_line",
        )
    with f3:
        sel_risk = st.multiselect(
            "Filter by Risk Level",
            options=sorted(df["Risk Classification"].unique()),
            key="cc_flt_risk",
        )
    with f4:
        sel_alg = st.multiselect(
            "Filter by Allergen",
            options=sorted(df["Allergen"].unique()),
            key="cc_flt_alg",
        )

    filtered = df.copy()
    if sel_prod:
        filtered = filtered[filtered["Potentially Exposed Product"].isin(sel_prod)]
    if sel_line:
        filtered = filtered[filtered["Production Line"].isin(sel_line)]
    if sel_risk:
        filtered = filtered[filtered["Risk Classification"].isin(sel_risk)]
    if sel_alg:
        filtered = filtered[filtered["Allergen"].isin(sel_alg)]

    st.dataframe(filtered, use_container_width=True, hide_index=True)

    if cleaning:
        with st.expander("Cleaning Verification Details & Uncertainty"):
            for c in cleaning:
                st.markdown(
                    f"- **{c.get('cleaning_record_id')}** on `{c.get('production_line_id')}` — "
                    f"Recorded: `{c.get('recorded_status')}`, Adequacy: `{c.get('evidence_adequacy')}`: "
                    f"{c.get('explanation', '')}"
                )
