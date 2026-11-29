"""Benchmark data-loading adapter for the comparison dashboard."""

from __future__ import annotations

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
EVAL_RESULTS_DIR = ROOT_DIR / "evaluation_results"

RUN_DIR = EVAL_RESULTS_DIR / "benchmark_runs" / "heldout_flashlite_v1"
EXPECTED_BENCHMARK_FILES = [
    RUN_DIR / "benchmark_summary.json",
    EVAL_RESULTS_DIR / "benchmark_summary.json",
    EVAL_RESULTS_DIR / "benchmark_results.json",
]


def load_benchmark_results() -> dict:
    """Load actual benchmark comparison results if produced by the backend, else PENDING."""
    for path in EXPECTED_BENCHMARK_FILES:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                metrics = data.get("metrics", [])
                if not isinstance(metrics, list) or not metrics or any(not isinstance(r, dict) for r in metrics):
                    raise ValueError("Invalid benchmark metrics")
                names = {"SINGLE_AGENT": "Single-Agent AI", "MULTI_AGENT": "Multi-Agent AI"}
                metrics = [dict(r, system=r.get("system") or names.get(r.get("architecture"), "Unknown")) for r in metrics]
                supplementary = None
                supplementary_message = "Supplementary verifier results unavailable."
                vp = path.parent / "benchmark_verifier_summary.json"
                if vp.is_file():
                    try:
                        candidate = json.loads(vp.read_text(encoding="utf-8"))
                        m, v = data["metadata"], candidate["metadata"]
                        if (m["model"] != v["model"] or sorted(m["paired_completed_cases"]) != sorted(v["paired_cases"]) or m["reference_status"] != v["reference_status"]):
                            raise ValueError("Benchmark metadata mismatch")
                        rows = candidate["metrics"]
                        if len(rows) != 2 or {r["architecture"] for r in rows} != set(names):
                            raise ValueError("Invalid verifier metrics")
                        supplementary = candidate
                        supplementary_message = ""
                    except (ValueError, KeyError, TypeError, OSError) as exc:
                        supplementary_message = f"Supplementary results not loaded: {type(exc).__name__}"
                return {
                    "status": "AVAILABLE",
                    "source_file": str(path.relative_to(EVAL_RESULTS_DIR)),
                    "verifier": supplementary,
                    "verifier_message": supplementary_message,
                    "metadata": data.get("metadata", {}),       
                    "metrics": metrics,
                    "cases": data.get("cases", []),
                }
            except Exception as exc:
                return {
                    "status": "ERROR",
                    "message": f"Failed to parse benchmark file {path.name}: {type(exc).__name__}",
                    "metadata": {},
                    "metrics": None,
                    "cases": [],
                }

    return {
        "status": "PENDING",
        "message": (
            "Benchmark results are pending. Actual evaluation data will be integrated "
            "after backend benchmarking is complete."
        ),
        "metadata": {},
        "metrics": None,
        "cases": [],
    }


def get_simulated_benchmark_preview() -> dict:
    """Return clearly labelled illustrative preview structure for UI layout verification only."""
    return {
        "status": "SIMULATED_PREVIEW",
        "disclaimer": (
            "SIMULATED LAYOUT PREVIEW ONLY â€” These placeholder numbers do not represent "
            "actual evaluation results and must not be cited as system performance."
        ),
        "metadata": {
            "dataset_name": "Layout Preview Fixture",
            "dataset_size": 0,
            "note": "Illustrative placeholder values for chart layout testing.",
        },
        "systems": ["Human Manual Review", "Single-Agent AI", "Multi-Agent AI"],
        "metrics": [
            {
                "system": "Human Manual Review",
                "allergen_accuracy": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "critical_miss_rate": 0.0,
                "label_discrepancy_detection": 0.0,
                "cross_contact_detection": 0.0,
                "false_alerts": 0,
                "verifier_error_detection": 0.0,
                "avg_execution_seconds": 0.0,
                "api_calls": 0,
                "estimated_cost_usd": 0.0,
            },
            {
                "system": "Single-Agent AI",
                "allergen_accuracy": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "critical_miss_rate": 0.0,
                "label_discrepancy_detection": 0.0,
                "cross_contact_detection": 0.0,
                "false_alerts": 0,
                "verifier_error_detection": 0.0,
                "avg_execution_seconds": 0.0,
                "api_calls": 0,
                "estimated_cost_usd": 0.0,
            },
            {
                "system": "Multi-Agent AI",
                "allergen_accuracy": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "critical_miss_rate": 0.0,
                "label_discrepancy_detection": 0.0,
                "cross_contact_detection": 0.0,
                "false_alerts": 0,
                "verifier_error_detection": 0.0,
                "avg_execution_seconds": 0.0,
                "api_calls": 0,
                "estimated_cost_usd": 0.0,
            },
        ],
    }
