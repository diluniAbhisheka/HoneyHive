"""Backend adapter and document validation utilities for AllerGuard AI."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from frontend.services.mock_service import run_simulated_assessment

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB per file
ALLOWED_EXTENSIONS = {".txt", ".pdf"}


def check_backend_readiness() -> dict:
    """Inspect backend module availability without making live Gemini calls."""
    modules_ok = True
    missing = []
    for mod in ("workflow.graph", "tools.case_evidence", "tools.agent_validation"):
        try:
            __import__(mod)
        except Exception as exc:
            modules_ok = False
            missing.append(f"{mod}: {type(exc).__name__}")

    has_api_key = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    return {
        "modules_available": modules_ok,
        "missing_modules": missing,
        "live_execution_enabled": modules_ok and has_api_key,
        "api_key_configured": has_api_key,
        "status_label": (
            "Backend Ready — Live Available"
            if modules_ok and has_api_key
            else "Backend Ready — API Key Missing"
            if modules_ok
            else "Backend Modules Unavailable"
        ),
    }


def validate_and_extract_upload(uploaded_file) -> dict:
    """Validate an uploaded TXT or text-based PDF file without saving to repo datasets."""
    if uploaded_file is None:
        return {"valid": False, "error": "No file provided."}

    filename = Path(getattr(uploaded_file, "name", "")).name
    if not filename:
        return {"valid": False, "error": "Invalid file name."}

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return {
            "valid": False,
            "filename": filename,
            "error": f"Unsupported file type '{ext or 'unknown'}'. Only .txt and text-based .pdf files are supported.",
        }

    raw_bytes = uploaded_file.getvalue()
    size_bytes = len(raw_bytes)
    if size_bytes == 0:
        return {
            "valid": False,
            "filename": filename,
            "size_bytes": 0,
            "error": f"File '{filename}' is empty (0 bytes).",
        }
    if size_bytes > MAX_UPLOAD_BYTES:
        return {
            "valid": False,
            "filename": filename,
            "size_bytes": size_bytes,
            "error": f"File '{filename}' exceeds the 5 MB size limit.",
        }

    if ext == ".txt":
        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = raw_bytes.decode("latin-1", errors="replace")
        if not text.strip():
            return {
                "valid": False,
                "filename": filename,
                "size_bytes": size_bytes,
                "error": f"Text file '{filename}' contains no readable text.",
            }
        return {
            "valid": True,
            "filename": filename,
            "extension": ext,
            "size_bytes": size_bytes,
            "text": text,
            "preview": text[:1500],
        }

    # Text-based PDF extraction via PyMuPDF (no OCR for scanned PDFs)
    try:
        import pymupdf

        with pymupdf.open(stream=raw_bytes, filetype="pdf") as doc:
            pages = [page.get_text() for page in doc]
            page_count = len(doc)
        text = "\n\n".join(pages).strip()
        if not text:
            return {
                "valid": False,
                "filename": filename,
                "size_bytes": size_bytes,
                "error": (
                    f"No extractable text found in '{filename}'. "
                    "Scanned or image-only PDFs are not supported without OCR."
                ),
            }
        return {
            "valid": True,
            "filename": filename,
            "extension": ext,
            "size_bytes": size_bytes,
            "page_count": page_count,
            "text": text,
            "preview": text[:1500],
        }
    except Exception as exc:
        return {
            "valid": False,
            "filename": filename,
            "size_bytes": size_bytes,
            "error": f"Could not extract text from PDF '{filename}' ({type(exc).__name__}).",
        }


def run_assessment(
    case_payload: dict,
    mode: str = "SIMULATED",
    sim_scenario: str = "DEV-001",
) -> dict:

    if mode == "SIMULATED":
        return run_simulated_assessment(
            case=case_payload,
            scenario_variant=sim_scenario,
        )

    if mode != "LIVE":
        return {
            "mode": mode,
            "workflow_status": "FAILED",
            "error": "Unsupported assessment mode.",
            "final_report": None,
        }

    try:
        from workflow.graph import workflow

        if not (
            os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
        ):
            raise RuntimeError(
                "Gemini API key is not configured."
            )

        state = workflow.invoke({
            "case": case_payload
        })

        return {
            **state,
            "mode": "LIVE",
            "is_fixture_result": False,
            "fixture_source": None,
            "custom_inputs_not_analyzed": False,
            "workflow_status": state.get(
                "workflow_status", "FAILED"
            ),
            "final_report": state.get("final_report"),
            "review_status": "HUMAN_REVIEW_REQUIRED",
            "production_release_authorized": False,
        }

    except Exception as exc:
        return {
            "mode": "LIVE",
            "workflow_status": "FAILED",
            "error": (
                f"Live execution failed: "
                f"{type(exc).__name__}"
            ),
            "final_report": None,
            "review_status": "HUMAN_REVIEW_REQUIRED",
            "production_release_authorized": False,
        }
