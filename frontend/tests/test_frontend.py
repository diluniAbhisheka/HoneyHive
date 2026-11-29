"""Automated tests for AllerGuard AI Streamlit frontend."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch
import pymupdf
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")

from frontend.theme import normalize_html
from frontend.components.evidence_viewer import collect_evidence_rows
from frontend.services.backend_adapter import (
    run_assessment,
    validate_and_extract_upload,
)
from frontend.services.benchmark_loader import load_benchmark_results
from frontend.services.mock_service import (
    get_default_dev001_case,
    run_simulated_assessment,
)
from frontend.views.qa_review import _build_export_record, _record_to_csv


@dataclass
class _FakeUpload:
    name: str
    data: bytes

    def getvalue(self) -> bytes:
        return self.data


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_app_startup_and_navigation():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    assert at.session_state["current_page"] == "Overview"

    # Load DEV-001 fixture via Overview button
    at.button(key="ov_load_dev001").click().run()
    assert not at.exception
    assert at.session_state["assessment_result"] is not None

    # Navigate across all pages and verify session state preservation
    for page_name in [
        "New Assessment",
        "AI Agent Analysis",
        "Risk Assessment",
        "Evidence Centre",
        "Human QA Review",
        "Benchmarking",
        "About the System",
        "Overview",
    ]:
        at.button(key=f"nav_{page_name}").click().run()
        assert not at.exception
        assert at.session_state["current_page"] == page_name
        assert at.session_state["assessment_result"] is not None


def test_reset_assessment_confirmation():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    at.button(key="ov_load_dev001").click().run()
    assert at.session_state["assessment_result"] is not None

    at.button(key="hdr_reset_btn").click().run()
    assert at.session_state["confirm_reset"] is True
    at.button(key="hdr_confirm_reset_btn").click().run()
    assert not at.exception
    assert at.session_state["assessment_result"] is None
    assert at.session_state["active_assessment"] is None


def test_wizard_triggers_and_validation():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    at.button(key="nav_New Assessment").click().run()
    assert not at.exception

    # Switch trigger to substitution and advance to step 2
    at.button(key="wiz_trig_substitution").click().run()
    at.button(key="wiz_s1_next").click().run()
    assert not at.exception
    assert at.session_state["wizard_step"] == 2
    assert at.session_state["wizard_data"]["trigger_type"] == "substitution"

    # Empty Case ID triggers validation error
    at.text_input(key="wiz_case_id_input").set_value("").run()
    assert any("Case ID is required" in err.value for err in at.error)

    # Restore Case ID and advance through steps 3, 4, 5
    at.text_input(key="wiz_case_id_input").set_value("TEST-SUB-001").run()
    at.button(key="wiz_s2_next").click().run()
    assert at.session_state["wizard_step"] == 3
    at.button(key="wiz_s3_next").click().run()
    assert at.session_state["wizard_step"] == 4
    at.button(key="wiz_s4_next").click().run()
    assert at.session_state["wizard_step"] == 5

    # Run simulated assessment
    at.button(key="wiz_run_sim_btn").click().run()
    assert not at.exception
    assert at.session_state["assessment_result"]["final_report"]["case_id"] == "TEST-SUB-001"


def test_upload_validation_txt_pdf_and_unsupported():
    txt_ok = validate_and_extract_upload(
        _FakeUpload("spec_v2.txt", b"Ingredients: Sugar, hazelnut paste.\nAllergen statement: Contains hazelnuts.")
    )
    assert txt_ok["valid"] is True
    assert "hazelnut" in txt_ok["text"]

    pdf_ok = validate_and_extract_upload(
        _FakeUpload("spec_v2.pdf", _make_pdf_bytes("Allergen statement: Contains milk and soy."))
    )
    assert pdf_ok["valid"] is True
    assert "milk and soy" in pdf_ok["text"]

    bad_ext = validate_and_extract_upload(_FakeUpload("malware.exe", b"MZ"))
    assert bad_ext["valid"] is False
    assert "Unsupported file type" in bad_ext["error"]

    empty_pdf = validate_and_extract_upload(_FakeUpload("scanned.pdf", _make_pdf_bytes("")))
    assert empty_pdf["valid"] is False
    assert "No extractable text" in empty_pdf["error"]


def test_simulated_scenarios_and_live_gate():
    case = get_default_dev001_case()

    recheck = run_simulated_assessment(case, scenario_variant="RECHECK_CYCLE")
    assert recheck["final_report"]["recheck_count"] == 1
    assert any(e["node"] == "prepare_recheck" for e in recheck["execution_log"])

    failed = run_simulated_assessment(case, scenario_variant="AGENT_FAILED")
    assert failed["workflow_status"] == "FAILED"
    assert failed["final_report"]["verification_status"] == "FINAL_VERIFICATION_INCOMPLETE"

    empty = run_simulated_assessment(case, scenario_variant="EMPTY_FINDINGS")
    assert empty["final_report"]["overall_assessment"] == "NO_DISCREPANCIES_DETECTED"
    assert empty["final_report"]["label_discrepancies"] == []

    with patch(
        "frontend.services.backend_adapter.os.getenv",
        return_value=None,
    ):
        live_res = run_assessment(case, mode="LIVE")
    assert live_res["workflow_status"] == "FAILED"
    assert live_res["production_release_authorized"] is False
    assert live_res["final_report"] is None


def test_evidence_extraction_qa_export_and_benchmark_pending(monkeypatch, tmp_path):
    res = run_simulated_assessment(get_default_dev001_case(), "DEV-001")
    rows = collect_evidence_rows(res)
    assert len(rows) > 0
    assert any(r["validation_status"] == "SUPPORTED" for r in rows)

    qa_state = {
        "reviewer_name": "Shalitha QA",
        "decision": "Corrections requested",
        "comments": "Update LBL-PRD-002-V2 to add Tree Nuts.",
        "timestamp": "2026-11-25 06:00:00 UTC",
    }
    export_obj = _build_export_record(res["final_report"], qa_state)
    assert export_obj["production_release_authorized"] is False
    csv_text = _record_to_csv(export_obj)
    assert "Shalitha QA" in csv_text

    from frontend.services import benchmark_loader

    monkeypatch.setattr(
        benchmark_loader,
        "EXPECTED_BENCHMARK_FILES",
        [tmp_path / "benchmark_summary.json"],
    )

    bench = load_benchmark_results()
    assert bench["status"] == "PENDING"
    assert "pending" in bench["message"].lower()


def test_qa_review_form_validation_in_apptest():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    at.button(key="ov_load_dev001").click().run()
    at.button(key="nav_Human QA Review").click().run()
    assert not at.exception

    # Submit empty reviewer name -> should show validation error
    at.button[0]  # ensure buttons exist
    for btn in at.button:
        if "Save QA Review Record" in btn.label:
            btn.click().run()
            break
    assert any("Reviewer Name is required" in err.value for err in at.error)


def test_html_normalization_prevents_markdown_code_blocks():
    sample = """
            <div class="ag-header">
                <div class="ag-brand">AllerGuard AI</div>
            </div>
    """
    normalized = normalize_html(sample)
    assert normalized.startswith('<div class="ag-header">')
    for line in normalized.splitlines():
        assert not line.startswith("    "), f"Line has >=4 leading spaces: {line!r}"


def test_no_unwrapped_unsafe_allow_html_in_components_or_views():
    frontend_dir = Path(__file__).resolve().parents[1]
    for folder in ("components", "views"):
        for py_file in (frontend_dir / folder).glob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            assert "unsafe_allow_html" not in content, (
                f"{py_file.name} should use theme.render_html() instead of raw st.markdown(..., unsafe_allow_html=True)"
            )


def test_rendered_html_elements_have_no_raw_markup_leakage():
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    assert not at.exception
    # Ensure no code blocks or markdown elements contain raw HTML header tags
    for code_block in at.code:
        assert "<div class=" not in code_block.value
        assert "<svg" not in code_block.value
    for md_block in at.markdown:
        assert "<div class=\"ag-header\">" not in md_block.value
    # Ensure st.html rendered the header and banners
    assert len(at.html) >= 2
    header_html = at.html[0].value if at.html else ""
    assert "ag-header" in header_html
    assert "AllerGuard AI" in header_html
