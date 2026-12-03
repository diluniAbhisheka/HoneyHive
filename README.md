# HoneyHive

**Intelligent Food Quality Assurance**  
*Every ingredient matters. Every finding verified.*

HoneyHive is a multi-agent decision-support prototype for biscuit manufacturing quality assurance (QA). It connects supplier specifications, ingredient and recipe records, production-line information, cleaning evidence and draft allergen labels to identify inconsistencies and potential cross-contact risks before human review.

> Research prototype using synthetic data. It does not certify regulatory compliance, establish product safety or authorize production release.
## 🎬 Project Demonstration

HoneyHive can be launched locally (`python project/main.py`) in simulated mode to demonstrate the complete workflow — from supplier specification changes to allergen verification, production cross-contact risk analysis, human QA review, and benchmarking.

> *The original pre-rebrand demonstration recording is preserved separately in `archive/original_submission/project-demo.mp4` and is excluded from the active product layout.*
## Problem and approach

Supplier changes, ingredient substitutions and incomplete declarations can affect several products at once. Reviewing documents separately can obscure downstream recipe and label impacts. Shared equipment introduces further uncertainty about potential cross-contact.

HoneyHive separates ingredient analysis, production risk analysis and independent evidence verification. The verifier examines original evidence as well as upstream findings and may request one targeted recheck. Independence here means a separate verification stage, not a different model or independent human expert.

## Features

- Supplier-change, substitution, new-product, label-review and production-review triggers.
- Three specialized AI agents with structured Pydantic outputs.
- Source indexing, evidence-reference validation and targeted evidence-coverage checks.
- Bounded rechecking and explicit failure reporting.
- Streamlit dashboard with eight pages, live and clearly identified simulated modes, and light/dark appearance.
- TXT and text-based PDF uploads (5 MB per file); no scanned-document OCR.
- Human QA review and JSON/CSV export; automated production release remains disabled.
- Single-agent comparison pipeline and saved benchmark dashboard.

## Architecture

```mermaid
flowchart TD
    A[Review case] --> B[Collect evidence and build source index]
    B --> C[Agent 1: Ingredient and Recipe Intelligence]
    C --> D[Agent 2: Production Risk Intelligence]
    D --> E[Agent 3: Independent Compliance Verifier]
    E --> F{Recheck requested and budget available?}
    F -->|Yes| G[Prepare targeted recheck]
    G -->|Agent 1 target| C
    G -->|Agent 2 target| D
    F -->|No| H[Final QA report]
    B -. Failure .-> H
    C -. Failure .-> H
    D -. Failure .-> H
    E -. Failure .-> H
    H --> I[Mandatory human QA review]
```

| Agent | Responsibility |
| --- | --- |
| Ingredient & Recipe Intelligence | Interpret specifications, identify allergens and affected recipes and products. |
| Production Risk Intelligence | Assess shared lines, potential cross-contact and cleaning evidence. |
| Independent Compliance Verifier | Examine original evidence and upstream findings, identify label discrepancies and request targeted rechecking. |

LangGraph coordinates execution. Evidence checks support traceability but do not establish semantic correctness. Failed or incomplete verification is reported explicitly; retained previous findings may require reverification. The report requires human review and sets `production_release_authorized` to `False`.

## Technology stack

Python 3.12.10, Streamlit, LangGraph, LangChain, Google Gemini, Pydantic, PyMuPDF, pandas, python-dotenv, JSON, CSV, unittest and pytest.

## Installation and launch

Run from the repository root using Python 3.12.10 (the tested version).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r project/requirements.txt
python -m pip check
python project/main.py
```

On macOS/Linux, activate with `source .venv/bin/activate`. Platform-specific installation has been tested on Windows; other platforms have not been verified. The alternative launcher is `python main.py`. Open the local URL printed by Streamlit (normally http://localhost:8501).

The application defaults to simulated mode. For live mode, create a local `.env` file at the repository root:

```dotenv
GOOGLE_API_KEY=your_own_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit credentials. Live mode requires internet access, a valid API key and an accessible Gemini model; provider quotas, charges and failures may apply. Do not send confidential documents to external AI services without authorization.

## Using the dashboard

1. Open **Overview** and select the desired execution mode.
2. Open **New Assessment** and configure the review case and evidence.
3. In simulated mode, inspect the clearly marked fixture output; custom inputs are not analyzed by AI in this mode. In live mode, submit the case for actual workflow execution.
4. Review **AI Agent Analysis**, **Risk Assessment** and **Evidence Centre**, including missing evidence and validation issues.
5. Record a human decision in **Human QA Review** and export the review record if needed. This does not authorize production release.
6. Open **Benchmarking** for saved comparative results and **About the System** for context.

## Dataset and evaluation

The synthetic dataset contains 20 ingredients, eight suppliers, five biscuit products, two production lines and 43 supplier specification documents. There are 24 development cases and eight reserved held-out cases covering compound ingredients, precautionary declarations, translation omissions, substitutions, missing/conflicting data, label mismatch, cross-contact and correct negatives. Draft reference answers are separated from agent inputs.

The completed benchmark `heldout_flashlite_v1` compares both architectures using Gemini 3.5 Flash Lite on eight paired cases (16 completed executions). References are provisional and have not been independently validated. The reserved cases are not a genuinely blinded external test set.

### Original benchmark

| Metric | Single agent | Multi-agent |
| --- | ---: | ---: |
| Completed cases | 8/8 | 8/8 |
| Initial allergen recall | 100% (43/43) | 67.44% (29/43) |
| Initial exact allergen profiles | 10/10 | 7/10 |
| Initial allergen precision | 100% | 100% |
| Initial critical miss rate | 0% | 32.56% |
| Label discrepancy detection | 6/6 | 6/6 |
| Exact label verification | 10/10 | 10/10 |
| Focal cross-contact detection | 1/1 | 1/1 |
| Evidence-reference validity | 84.38% (81/96) | 93.68% (178/190) |
| Targeted evidence coverage | 72.88% (43/59) | 69.57% (48/69) |
| Mean recorded execution duration | 8.013 s | 18.887 s |
| Rechecks | 0 | 0 |

The original multi-agent allergen score uses Agent 1 output, not the final verifier profile. The single-agent baseline was faster and had higher initial recall. Cost, API-call counts, general false-alert rates and verifier error-detection rates were not measured in this benchmark.

### Supplementary final-verifier analysis

A post-hoc analysis of the saved outputs evaluates final label expected-confirmed-allergen profiles on reference-known products. Both architectures achieved 43/43 reference allergen instances and 10/10 exact profiles, with no scored false positives. In SCN-004, the multi-agent verifier recovered all 14 observed upstream omissions across three additional affected products. The upstream output was not reconciled and no recheck occurred in this benchmark.

This demonstrates an observed verification recovery mechanism, not general superiority or a validated safety guarantee. The original scores remain preserved. The multi-agent architecture took approximately 2.36 times as long on average and had lower targeted evidence coverage, despite higher reference validity.

### Reproducing the evaluation

Saved results are under `evaluation_results/benchmark_runs/heldout_flashlite_v1/`, including raw results, manifest, original summary and supplementary verifier summary.

```powershell
python -m evaluation.score_benchmark --run-name heldout_flashlite_v1
python -m evaluation.score_verifier --run-name heldout_flashlite_v1
```

These commands rescore saved outputs without new model calls. A new live run requires credentials and may produce different outputs:

```powershell
python -m evaluation.run_benchmark --split held_out --model gemini-3.5-flash-lite --run-name heldout_reproduction
```

Use a new run name to preserve original results. Earlier Gemini 2.5 Flash attempts encountered provider errors and are not included in the completed comparison.

## Testing

`pytest.ini` configures default test discovery to run **offline tests only** and explicitly excludes `tests/live/` and `tools/test_gemini.py` so automated regression runs never consume Gemini API credits.

```powershell
python -m pip install -r project/requirements-dev.txt

# Run the complete offline regression suite (164 tests)
python -m pytest -v

# Or run individual offline suites explicitly:
python -m pytest frontend/tests -v
python -m unittest evaluation.test_score_benchmark evaluation.test_score_verifier -v
python -m unittest tools.test_case_evidence tools.test_evidence_validator tools.test_source_index tools.test_structured_evidence tools.test_evidence_upgrade tools.test_review_triggers tests.integration.test_workflow_logic tests.integration.test_workflow_validation tests.integration.test_baseline_pipeline tests.unit.test_agent_inputs tests.unit.test_schema_compatibility tests.unit.test_live_adapter tools.test_uploaded_evidence -v
```

Recorded results across offline suites: 120 backend unit/integration tests, 32 frontend tests, three original scoring tests and nine supplementary scoring tests (164 distinct tests). These are software-behavior tests, not measures of allergen safety or model accuracy. Live Gemini API scripts live under `tests/live/` and must be invoked explicitly (e.g., `python -m tests.live.test_workflow`).

## Repository structure

```text
project/             Application launcher and pinned dependencies
frontend/            Streamlit dashboard, services and frontend tests
agents/              Specialized agents and structured schemas
baseline/            Single-agent comparison pipeline
workflow/            LangGraph state, nodes and routing
tools/               Evidence collection, indexing, validation and tool tests
tests/               Organized test suites (unit/, integration/, live/)
data/                Synthetic records, cases and provisional references
evaluation/          Benchmark runner, scoring and validation
evaluation_results/  Saved execution and test evidence
test_fixtures/       Offline test fixtures
docs/                Technical documentation and archived proposal
archive/             Preserved original submission artifacts (outside active app)
pytest.ini           Offline-safe pytest discovery configuration
main.py              Alternative application launcher
requirements.txt     Convenience copy of application dependencies
```

Keep the supporting directories alongside `project/`; the launcher depends on the repository layout.

## Limitations and responsible use

- Independent semantic review of reference answers and the planned human baseline are incomplete. No human-versus-AI performance claim is made.
- Eight synthetic held-out cases are insufficient to establish industrial effectiveness, regulatory validity or generalization.
- Evidence-reference validity is not factual correctness; targeted coverage is not exhaustive.
- Shared equipment indicates potential cross-contact, not confirmed contamination. A recorded cleaning PASS does not establish allergen removal effectiveness.
- Missing or conflicting evidence, model errors and unresolved findings require human review.
- One recheck cycle may leave issues unresolved. Live provider failures can prevent completion.
- Qualified QA personnel, validated cleaning procedures, laboratory testing and applicable legal review remain necessary.

## Documentation and acknowledgments

- [Original project proposal (historical archive)](docs/Proposal.docx)
- [Workflow documentation](docs/Workflow.md)
- [Technical details and AI-use disclosure](docs/PROJECT_DETAILS.md)
- [Dataset documentation](data/README.md)
- [Held-out review notes](data/cases/HELD_OUT_REVIEW.md)

Originally developed by SLIIT contributors (D. A. Abeynayake, R. M. T. S. Rathnayake, R. M. H. T. Rathnayake, and M. M. G. A. S. Karunarathna). Google Gemini is used for runtime AI analysis. ChatGPT, Google Antigravity, and Claude assisted with development, synthetic test material, evaluation tooling, and documentation. See `docs/PROJECT_DETAILS.md` for the complete AI-tool and third-party component disclosure.
