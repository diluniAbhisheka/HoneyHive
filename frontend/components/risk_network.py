"""Production cross-contact risk network visualization and filterable risk table."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

from frontend.theme import is_light_theme


def build_exposure_network_dot(
    case: dict,
    agent2_result: dict,
    product_map: dict,
    line_map: dict,
    allergen_map: dict,
) -> str:
    """Build a Graphviz DOT graph showing Ingredient -> Product -> Line -> Exposed Products & Cleaning."""
    light = is_light_theme()

    node_font = "#0F172A" if light else "#F1F5F9"
    edge_color = "#475569" if light else "#94A3B8"
    edge_font = "#334155" if light else "#E2E8F0"

    blue_c, blue_bg = ("#0369A1", "#E0F2FE") if light else ("#38BDF8", "#132338")
    teal_c, teal_bg = ("#0F766E", "#CCFBF1") if light else ("#2DD4BF", "#112A2E")
    green_c, green_bg = ("#047857", "#DCFCE7") if light else ("#34D399", "#132928")
    amber_c, amber_bg = ("#92400E", "#FEF3C7") if light else ("#FCD34D", "#2B2314")
    red_c, red_bg = ("#B91C1C", "#FEE2E2") if light else ("#FCA5A5", "#2B161B")
    clean_bg = "#F1F5F9" if light else "#1E293B"

    lines_dot = [
        "digraph ProductionExposure {",
        '  rankdir=LR;',
        '  bgcolor="transparent";',
        '  pad="0.20";',
        '  nodesep="0.45";',
        '  ranksep="0.65";',
        f'  node [shape=box, style="rounded,filled", fontname="Inter, Helvetica, Arial, sans-serif", fontsize=12, fontcolor="{node_font}", penwidth=1.8, margin="0.18,0.10"];',
        f'  edge [color="{edge_color}", fontname="Inter, Helvetica, Arial, sans-serif", fontsize=11, fontcolor="{edge_font}", penwidth=1.5];',
    ]

    ing_id = (case or {}).get("ingredient_id")
    if ing_id:
        lines_dot.append(
            f'  "{ing_id}" [label=<<B>Changed Ingredient</B><BR/>{html.escape(str(ing_id))}>, color="{blue_c}", fillcolor="{blue_bg}"];'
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
            f'  "{lid}" [label=<<B>Production Line</B><BR/>{html.escape(str(lid))}: {html.escape(str(lname))}<BR/>New: {html.escape(alg_label)}>, '
            f'color="{teal_c}", fillcolor="{teal_bg}"];'
        )

        for apid in impact.get("affected_product_ids", []):
            apname = product_map.get(apid, {}).get("product_name", apid)
            lines_dot.append(
                f'  "{apid}" [label=<<B>Affected Product</B><BR/>{html.escape(str(apid))}: {html.escape(str(apname))}>, color="{teal_c}", fillcolor="{green_bg}"];'
            )
            if ing_id:
                lines_dot.append(f'  "{ing_id}" -> "{apid}" [label=" recipe "];')
            lines_dot.append(f'  "{apid}" -> "{lid}" [label=" manufactured on "];')

        for epid in impact.get("potentially_exposed_product_ids", []):
            epname = product_map.get(epid, {}).get("product_name", epid)
            matching_risks = [r for r in risks if r.get("potentially_affected_product_id") == epid]
            risk_lvl = matching_risks[0].get("risk_level", "UNKNOWN") if matching_risks else "UNKNOWN"
            if risk_lvl == "HIGH":
                node_color, fill_color = red_c, red_bg
            elif risk_lvl in ("MEDIUM", "UNKNOWN"):
                node_color, fill_color = amber_c, amber_bg
            else:
                node_color, fill_color = green_c, green_bg
            lines_dot.append(
                f'  "{epid}" [label=<<B>Potentially Exposed</B><BR/>{html.escape(str(epid))}: {html.escape(str(epname))}<BR/>Risk: {html.escape(str(risk_lvl))}>, '
                f'color="{node_color}", fillcolor="{fill_color}"];'
            )
            lines_dot.append(
                f'  "{lid}" -> "{epid}" [label=" potential cross-contact ", color="{node_color}", fontcolor="{node_color}", style="dashed"];'
            )

    for cln in cleaning_list:
        cid = cln.get("cleaning_record_id", "CLN")
        lid = cln.get("production_line_id", "LINE")
        adequacy = cln.get("evidence_adequacy", "UNKNOWN")
        rec_stat = cln.get("recorded_status", "N/A")
        c_color = green_c if adequacy == "ADEQUATE" else amber_c
        lines_dot.append(
            f'  "{cid}" [label=<<B>Cleaning {html.escape(str(cid))}</B><BR/>Status: {html.escape(str(rec_stat))} | Adequacy: {html.escape(str(adequacy))}>, '
            f'color="{c_color}", fillcolor="{clean_bg}"];'
        )
        lines_dot.append(
            f'  "{cid}" -> "{lid}" [label=" cleaning control ", style="dotted", color="{c_color}", fontcolor="{c_color}"];'
        )

    lines_dot.append("}")
    return "\n".join(lines_dot)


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
