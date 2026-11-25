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

METRIC_COLUMNS = [
    ("allergen_accuracy", "Allergen Accuracy"),
    ("precision", "Precision"),
    ("recall", "Recall"),
    ("f1_score", "F1-Score"),
    ("critical_miss_rate", "Critical Allergen Miss Rate"),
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
                "footnote": "Human vs Single vs Multi-Agent",
                "tone": "teal",
            },
        ]
    )

    df = pd.DataFrame(metrics_rows)
    st.markdown("### Grouped Performance Comparison")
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
            "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
            "encoding": {
                "x": {"field": "Metric", "type": "nominal", "axis": {"labelAngle": -20, "labelColor": "#CBD5E1"}},
                "xOffset": {"field": "system"},
                "y": {"field": "Score", "type": "quantitative", "scale": {"domain": [0, 1]}, "axis": {"labelColor": "#CBD5E1"}},
                "color": {
                    "field": "system",
                    "type": "nominal",
                    "scale": {"range": ["#94A3B8", "#38BDF8", "#2DD4BF"]},
                    "legend": {"labelColor": "#F1F5F9", "titleColor": "#94A3B8"},
                },
                "tooltip": ["system", "Metric", "Score"],
            },
            "background": "#131E30",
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
                "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
                "encoding": {
                    "x": {"field": "system", "type": "nominal", "axis": {"labelColor": "#CBD5E1"}},
                    "y": {"field": "avg_execution_seconds", "type": "quantitative", "axis": {"labelColor": "#CBD5E1"}},
                    "color": {"value": "#38BDF8"},
                },
                "background": "#131E30",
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
    st.dataframe(df.rename(columns=rename_map), use_container_width=True, hide_index=True)


def render_benchmarking() -> None:
    """Render the Benchmarking Comparison Dashboard."""
    st.title("Benchmark Comparison Dashboard")
    st.caption(
        "Comparative evaluation layout for Human Manual Review, Single-Agent AI Baseline, "
        "and Multi-Agent AI Workflow."
    )

    bench = load_benchmark_results()

    if bench["status"] == "AVAILABLE" and bench.get("metrics"):
        st.success(f"Loaded evaluation results from `{bench.get('source_file')}`.")
        metrics_rows = bench["metrics"] if isinstance(bench["metrics"], list) else []
        _render_benchmark_layout(metrics_rows, bench.get("metadata", {}), is_preview=False)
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
