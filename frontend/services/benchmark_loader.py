"""Benchmark data-loading adapter for the comparison dashboard."""

from __future__ import annotations

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
EVAL_RESULTS_DIR = ROOT_DIR / "evaluation_results"

EXPECTED_BENCHMARK_FILES = [
    EVAL_RESULTS_DIR / "benchmark_summary.json",
    EVAL_RESULTS_DIR / "benchmark_results.json",
]


def load_benchmark_results() -> dict:
    """Load actual benchmark comparison results if produced by the backend, else PENDING."""
    for path in EXPECTED_BENCHMARK_FILES:
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                return {
                    "status": "AVAILABLE",
                    "source_file": str(path.name),
                    "metadata": data.get("metadata", {}),
                    "metrics": data.get("metrics", {}),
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
            "SIMULATED LAYOUT PREVIEW ONLY — These placeholder numbers do not represent "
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
