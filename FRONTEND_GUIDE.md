# HoneyHive — Frontend Guide & Integration Handoff

**Application:** HoneyHive (*Intelligent Food Quality Assurance*)  
**Tagline:** *Every ingredient matters. Every finding verified.*  
**Domain:** Food Manufacturing Quality Assurance  
**Frontend Branch:** `Shalitha`  
**Backend Branch:** `Abhisheka`  

---

## 1. Frontend Architecture

```text
frontend/
├── __init__.py
├── app.py                          # Main Streamlit entry point & session state router
├── theme.py                        # Design tokens & CSS injection
├── assets/
│   └── styles.css                  # HoneyHive warm honey & honeycomb SaaS theme (light/dark)
├── components/
│   ├── __init__.py
│   ├── header.py                   # Three-hexagon HoneyHive logo, branding, badges, reset action
│   ├── sidebar.py                  # Workspace & System navigation shell
│   ├── metric_cards.py             # KPI metric card components
│   ├── status_indicators.py        # Accessible non-color-only badges, simulated & safety banners
│   ├── workflow_visualization.py   # LangGraph Graphviz orchestration diagram & agent cards
│   ├── label_comparison.py         # Allergen breakdown & side-by-side label comparison
│   ├── risk_network.py             # Shared-line cross-contact Graphviz network & filterable table
│   └── evidence_viewer.py          # Evidence extraction, source_index validation & card viewer
├── views/
│   ├── __init__.py
│   ├── overview.py                 # Executive operations dashboard
│   ├── new_assessment.py           # 5-step assessment wizard & document upload validator
│   ├── agent_analysis.py           # Multi-agent orchestration & detailed findings
│   ├── risk_assessment.py          # Label discrepancies, allergen intelligence & exposure network
│   ├── evidence_centre.py          # Filterable evidence transparency workspace
│   ├── qa_review.py                # Mandatory Human QA review & JSON/CSV export
│   ├── benchmarking.py             # Human vs Single-Agent vs Multi-Agent comparison layout
│   └── about.py                    # System architecture & backend readiness check
├── services/
│   ├── __init__.py
│   ├── backend_adapter.py          # Backend readiness, TXT/PDF upload validation & mode router
│   ├── mock_service.py             # Fixture loader (DEV-001, edge-case scenarios, repo datasets)
│   └── benchmark_loader.py         # Adapter for evaluation_results/benchmark_summary.json
└── tests/
    ├── __init__.py
    └── test_frontend.py            # Streamlit AppTest & pytest suite

.streamlit/
└── config.toml                     # Dark theme & headless server configuration
```

---

## 2. Design System

- **Theme:** HoneyHive Enterprise Food QA — Warm Honey & Honeycomb Design System (native Streamlit Light & Dark mode)
- **Light-Mode Palette:**
  - Main background: `#FFFBF5` | Sidebar: `#F5E8CF` | Cards: `#FFFFFF` | Borders: `#E7D4A5`
  - Primary honey gold: `#F59E0B` | Secondary amber: `#D97706` | Honeycomb accent: `#FDE68A`
  - Primary text: `#442A17` | Secondary text: `#78716C` | Primary button text: `#422006`
- **Dark-Mode Palette:**
  - Main background: `#1C1917` | Sidebar: `#211C17` | Cards: `#292524` | Elevated: `#36302A` | Borders: `#57534E`
  - Primary accent: `#FBBF24` | Secondary accent: `#F59E0B`
  - Primary text: `#FAF5E9` | Secondary text: `#D6D3D1`
- **Semantic Colours:** Red for critical risks, green for success, and amber for warnings with accessible contrast in both light and dark modes.
- **Accessibility:** All risk and workflow statuses pair semantic color with explicit icon/text indicators.
- **Safety:** Uploaded document previews are rendered via `st.code` / `html.escape` and never executed as HTML.

---

## 3. Installation & Startup

### Required Dependencies
All dependencies are already listed in `requirements.txt` (`streamlit`, `pandas`, `pydantic`, `PyMuPDF`, `langgraph`, `langchain`, `langchain-google-genai`, `python-dotenv`).

### Launch the Frontend
From the repository root:

```bash
streamlit run frontend/app.py
```

### Run Frontend & Backend Tests
```bash
# Run all offline tests safely (live API tests in tests/live/ are excluded via pytest.ini)
pytest -v

# Or target individual suites:
pytest frontend/tests/test_frontend.py -v
pytest tests/integration/test_workflow_logic.py -v
```

---

## 4. Navigation & Features

1. **Overview:** Active assessment KPIs (affected products, confirmed vs. precautionary allergens separated, label discrepancies, cross-contact risks, unresolved findings, QA status), quick-load `DEV-001` fixture, workflow summary, and recommended actions.
2. **New Assessment (5-Step Wizard):**
   - **Step 1:** Select from the 5 backend-supported change triggers (`supplier_change`, `substitution`, `new_product`, `label_review`, `production_review`).
   - **Step 2:** Conditional configuration populated from repository datasets (`products.json`, `ingredients.csv`, `suppliers.csv`, `production_lines.json`, `allergens.json`).
   - **Step 3:** Upload `.txt` and text-based `.pdf` specifications (up to 5 MB; scanned PDFs/OCR explicitly unsupported) with safe text previews.
   - **Step 4:** Full input summary with edit links.
   - **Step 5:** **Run Simulated Assessment** (with optional edge-case scenario selector: `DEV-001`, `RECHECK_CYCLE`, `AGENT_FAILED`, `EMPTY_FINDINGS`) and gated Live mode button.
3. **AI Agent Analysis:** Graphviz LangGraph orchestration diagram (`evidence_processor -> agent1 -> agent2 -> agent3 -> prepare_recheck? -> final_report -> Human QA`), measured durations when present, independent verification checks, and raw JSON.
4. **Risk Assessment:**
   - **Label Discrepancy Comparison:** Side-by-side Draft Label vs. Expected Confirmed Allergens with missing/unsupported highlights.
   - **Allergen Intelligence:** Strictly separates Confirmed, Precautionary, Newly Introduced, and Removed allergens.
   - **Production Cross-Contact Network:** Graphviz exposure network (`Ingredient -> Affected Product -> Production Line -> Potentially Exposed Products + Cleaning Controls`) + filterable risk register.
5. **Evidence Centre:** Extracts all cited `EvidenceReference` items, cross-checks `source_id` against `source_index`, and filters by Agent, Product, Source Type, Validation Status, and keyword.
6. **Human QA Review:** Mandatory human sign-off form (stored in session state only), mandatory safety notice, and JSON/CSV audit export.
7. **Benchmarking:** Compares Human Manual Review, Single-Agent AI, and Multi-Agent AI. Defaults to a clean pending empty state until backend benchmark files are available.
8. **About the System:** Product overview, core capabilities, responsible AI notice, and contributor attribution.

---

## 5. Simulated Mode Notice

In **Simulated Mode** (default during independent frontend development):
- No live Gemini API calls are executed.
- `DEV-001` uses the recorded end-to-end fixture from `evaluation_results/DEV-001_end_to_end.txt` combined with real `tools.case_evidence.build_evidence`, `tools.source_index.build_source_index`, and `tools.agent_validation.validate_agent_output`.
- Custom uploaded documents are validated in session memory, and the UI explicitly informs the user that simulated fixture findings are not live AI analyses of those uploaded files.

---

## 6. Integration Handoff for Abhisheka

### Where the Frontend Calls the Backend
- **File:** `frontend/services/backend_adapter.py` -> `run_assessment(case_payload, mode, sim_scenario)`
- **Target Live Call:**
  ```python
  from workflow.graph import workflow
  result = workflow.invoke({"case": case_payload}, config={"recursion_limit": 25})
  ```

### Expected Input & Output Contracts
- **Input (`case_payload`):** Matches `tools/case_evidence.py` (`case_id`, `trigger_type`, `product_id`, `ingredient_id`, `substitute_id`, `production_line_id`, `recipe_ingredient_ids`, `draft_labels`, `old_specification`, `new_specification`).
- **Output (`result`):** Matches `WorkflowState` in `workflow/state.py` and `final_report` in `workflow/nodes.py` (`final_report`, `execution_log`, `source_index`, `evidence`, `workflow_status`, `review_status`).

### Recommended Backend Enhancement for Uploaded Documents
Currently, `tools/case_evidence.py` (`read_spec`) reads specification files only from `data/suppliers/specifications/<filename>`.  
When the user uploads custom `.txt` or `.pdf` files in the Streamlit UI, the frontend attaches them to `case_payload["uploaded_documents"]` as:
```json
[
  {
    "document_id": "uploaded_spec.pdf",
    "role": "previous | proposed | supporting",
    "size_bytes": 12345,
    "text": "Extracted plain text..."
  }
]
```
**Integration request:** In `build_evidence(case)`, check `case.get("uploaded_documents")` so user-uploaded document text can be added directly to `docs` without writing temporary files into `data/suppliers/specifications/`.

### Integrating Benchmark Results
Place the completed benchmark output at `evaluation_results/benchmark_summary.json` (or `benchmark_results.json`) with:
```json
{
  "metadata": { "dataset_name": "...", "dataset_size": 20 },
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
      "estimated_cost_usd": 0.0
    }
  ],
  "cases": []
}
```
`frontend/services/benchmark_loader.py` will automatically detect and render it on the **Benchmarking** page.
