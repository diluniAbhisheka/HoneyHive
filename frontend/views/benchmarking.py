"""Benchmark comparison dashboard page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from frontend.components.metric_cards import render_metric_row
from frontend.components.status_indicators import render_empty_state
from frontend.services.benchmark_loader import (
    get_simulated_benchmark_preview,
    load_benchmark_results,
)
from frontend.theme import get_palette, is_light_theme

METRIC_COLUMNS = [
    ("allergen_accuracy", "Initial profile accuracy"),
    ("precision", "Initial precision"),
    ("recall", "Initial recall"),
    ("f1_score", "Initial F1"),
    ("critical_miss_rate", "Initial confirmed-allergen miss rate"),      
    ("label_discrepancy_detection", "Label Discrepancy Detection"),
    ("cross_contact_detection", "Cross-Contact Detection"),     
    ("false_alerts", "False Alerts"),
    ("verifier_error_detection", "Verifier Error Detection"),   
    ("avg_execution_seconds", "Execution Time (s)"),
    ("api_calls", "API Usage (Calls)"),
    ("estimated_cost_usd", "Estimated API Cost (USD)"),
]


def _render_benchmark_layout(metrics_rows: list[dict], metadata: dict, is_preview: bool) -> None:
    if is_preview:
        st.warning(
            "SIMULATED LAYOUT PREVIEW ONLY — Placeholder values are shown solely to verify "
            "dashboard layout and chart rendering. Actual evaluation metrics are pending."
        )

    palette = get_palette()
    light = is_light_theme()
    chart_text = palette["text_primary"]
    chart_grid = palette["border"]
    chart_series = ["#D97706", "#442A17", "#0369A1"] if light else ["#FBBF24", "#A8A29E", "#38BDF8"]
    axis_cfg = {
        "labelColor": chart_text,
        "titleColor": chart_text,
        "gridColor": chart_grid,
        "domainColor": chart_grid,
        "tickColor": chart_grid,
    }
    legend_cfg = {"labelColor": chart_text, "titleColor": chart_text}

    render_metric_row(
        [
            {
                "label": "Evaluation Dataset",
                "value": metadata.get("dataset_name", "Pending"),
                "footnote": "Source dataset",
                "tone": "blue",
            },
            {
                "label": "Dataset Size",
                "value": metadata.get("dataset_size", 0),       
                "footnote": "Evaluated cases",
                "tone": "default",
            },
            {
                "label": "Systems Compared",
                "value": len(metrics_rows),
                "footnote": "Illustrative systems" if is_preview else "Measured AI architectures",   
                "tone": "teal",
            },
        ]
    )

    df = pd.DataFrame(metrics_rows)
    for field, _ in METRIC_COLUMNS:
        if field not in df:
            df[field] = None
    st.markdown("### Initial allergen and focal detection comparison")
    if not is_preview:
        st.caption("Multi-agent initial allergen metrics measure Agent 1, not the final verifier. Label and cross-contact detection use the original scorer scope.")
    chart_fields = [
        "allergen_accuracy",
        "precision",
        "recall",
        "f1_score",
        "label_discrepancy_detection",
        "cross_contact_detection",
    ]
    melted = df.melt(
        id_vars=["system"],
        value_vars=[c for c in chart_fields if c in df.columns],
        var_name="Metric",
        value_name="Score",
    )
    st.vega_lite_chart(
        melted,
        {
            "config": {"axis": axis_cfg, "legend": legend_cfg, "view": {"stroke": "transparent"}},
            "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
            "encoding": {
                "x": {"field": "Metric", "type": "nominal", "axis": {"labelAngle": -20}},
                "xOffset": {"field": "system"},
                "y": {"field": "Score", "type": "quantitative", "scale": {"domain": [0, 1]}},
                "color": {
                    "field": "system",
                    "type": "nominal",
                    "scale": {"range": chart_series},
                },
                "tooltip": ["system", "Metric", "Score"],
            },
            "background": "transparent",
            "height": 280,
        },
        use_container_width=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Execution Time Comparison (s)")
        st.vega_lite_chart(
            df,
            {
                "config": {"axis": axis_cfg, "legend": legend_cfg, "view": {"stroke": "transparent"}},
                "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
                "encoding": {
                    "x": {"field": "system", "type": "nominal"},
                    "y": {"field": "avg_execution_seconds", "type": "quantitative"},
                    "color": {
                        "field": "system",
                        "type": "nominal",
                        "scale": {"range": chart_series},
                        "legend": None,
                    },
                    "tooltip": ["system", "avg_execution_seconds"],
                },
                "background": "transparent",
                "height": 220,
            },
            use_container_width=True,
        )
    with c2:
        st.markdown("### Estimated API Cost & Usage")
        st.dataframe(
            df[["system", "api_calls", "estimated_cost_usd"]],  
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("### Detailed Benchmark Metrics Table")
    rename_map = {"system": "System", **{k: v for k, v in METRIC_COLUMNS}}
    rename_map.update({"evidence_reference_validity": "Evidence-reference validity", "evidence_coverage": "Evidence coverage"})
    st.dataframe(df.drop(columns=["counts"], errors="ignore").rename(columns=rename_map), use_container_width=True, hide_index=True)
    if not is_preview:
        st.caption("Blank values mean unavailable or undefined, not zero. Evidence checks are not semantic proof.")


def _render_verifier(bench: dict) -> None:
    st.markdown("### Final label allergen profiles and verifier recovery")
    v = bench.get("verifier")
    if not v:
        st.warning(bench.get("verifier_message", "Supplementary results unavailable."))
        return
    names = {"SINGLE_AGENT": "Single-Agent AI", "MULTI_AGENT": "Multi-Agent AI"}
    initial = {r["system"]: r.get("recall") for r in bench["metrics"]}
    rows = []
    for r in v["metrics"]:
        name = names[r["architecture"]]
        c = r.get("counts", {})
        rows.append({"System": name, "Initial recall": initial.get(name), "Final recall": r.get("final_recall"), "Final profile accuracy": r.get("final_profile_accuracy"), "Final precision": r.get("final_precision"), "Final F1": r.get("final_f1"), "Final miss rate": r.get("final_miss_rate"), "Initial omissions": c.get("upstream_misses"), "Recovered": c.get("recovered"), "Newly missed": c.get("newly_missed")})
        if r["architecture"] == "MULTI_AGENT":
            rate = r.get("observed_verifier_recovery_rate")
            st.metric("Observed verifier recovery", "Not defined" if rate is None else f"{rate:.1%}", help="Recovery of observed initial omissions only")
            st.write(f"Recovered {c.get('recovered', 'N/A')} of {c.get('upstream_misses', 'N/A')} initial omissions.")
    frame = pd.DataFrame(rows)
    st.bar_chart(frame.set_index("System")[["Initial recall", "Final recall"]], stack=False)
    st.dataframe(frame, hide_index=True, use_container_width=True)
    st.caption(v["metadata"].get("scope", "Supplementary post-hoc scoring"))


def render_benchmarking() -> None:
    """Render the Benchmarking Comparison Dashboard."""
    st.title("Benchmark Comparison Dashboard")
    st.caption(
        "Single-Agent AI Baseline versus Multi-Agent AI Workflow. Human baseline not measured."
    )

    bench = load_benchmark_results()

    if bench["status"] == "AVAILABLE" and bench.get("metrics"): 
        st.success(f"Loaded evaluation results from `{bench.get('source_file')}`.")
        metrics_rows = bench["metrics"] if isinstance(bench["metrics"], list) else []
        _render_benchmark_layout(metrics_rows, bench.get("metadata", {}), is_preview=False)
        _render_verifier(bench)
        metadata = bench.get("metadata", {})
        st.markdown("### Evaluation scope and limitations")
        st.write(f"Model: {metadata.get('model', 'Unknown')} | Reference status: {metadata.get('reference_status', 'Unknown')}")
        st.caption(metadata.get("metric_scope", "Metric scope unavailable."))
        st.warning("Synthetic reserved scenarios and provisional reference answers; independent semantic review and human baseline are incomplete. Supplementary scoring is post-hoc. Results do not establish production safety or superiority in final accuracy.")
        if bench.get("cases"):
            st.markdown("### Case-Level Evaluation Results")    
            st.dataframe(pd.DataFrame(bench["cases"]), use_container_width=True, hide_index=True)
        return

    if bench["status"] == "ERROR":
        st.error(bench["message"])

    render_empty_state(
        "Benchmark Results Pending",
        bench.get(
            "message",
            "Benchmark results are pending. Actual evaluation data will be integrated after backend benchmarking is complete.", 
        ),
    )

    show_preview = st.toggle(
        "Show Simulated Layout Preview (Placeholder Structure Only)",
        value=False,
        key="bench_preview_toggle",
        help="Inspect the comparison dashboard layout using zeroed placeholder metrics.",
    )
    if show_preview:
        preview = get_simulated_benchmark_preview()
        _render_benchmark_layout(preview["metrics"], preview["metadata"], is_preview=True)
