# Supplier-to-Label Allergen Change Verification System

**Pocket Rockets – SLIIT | Innodata AI Catalyst ’26 | Manufacturing**

An AI-powered decision-support prototype for reviewing allergen information across supplier specifications, biscuit recipes, production records and draft product labels. It helps quality assurance (QA) teams identify discrepancies and potential cross-contact risks when manufacturing information changes.

> **Development status — 25 November 2026:** Backend workflow and single-agent baseline implemented. Frontend integration, held-out validation and comparative live evaluation are pending. This prototype does not certify food safety, establish legal compliance or authorize production release.

## Problem and solution

Supplier specification changes, compound ingredients, substitutions and translation omissions can introduce inconsistencies between ingredient records and product labels. Shared production equipment and incomplete cleaning records can introduce additional uncertainty. Reviewing these records separately may obscure downstream impacts.

Our approach separates ingredient and recipe analysis, production risk analysis and independent verification into three specialized agents. The verifier examines source evidence as well as upstream findings and can request a bounded recheck. A human QA reviewer remains responsible for decisions. The expected benefit over a single-agent approach is a hypothesis to be evaluated, not a demonstrated performance improvement.

## Supported review triggers

| Trigger | Purpose |
| --- | --- |
| `supplier_change` | Review changed supplier specifications and affected recipes. |
| `substitution` | Assess a proposed ingredient replacement. |
| `new_product` | Review a new product or variant. |
| `label_review` | Check draft label declarations against evidence. |
| `production_review` | Assess production-line and potential cross-contact concerns. |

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
    H --> I[Mandatory human QA review outside graph]
```

| Agent | Responsibility |
| --- | --- |
| Ingredient & Recipe Intelligence | Interpret supplier information, identify allergen findings and affected products. |
| Production Risk Intelligence | Review shared lines, potential cross-contact and cleaning evidence. |
| Independent Compliance Verifier | Examine original evidence and upstream findings, identify label discrepancies and request targeted rechecking. |

LangGraph executes the agents sequentially. Structured Pydantic outputs, source indexing, evidence-reference checks and evidence-coverage checks support traceability. At most one targeted recheck cycle is permitted. Failures route to a final report; previous verifier findings, when retained after failure, are preliminary and require reverification. Evidence checks do not establish factual correctness.

The report sets `review_status` to `HUMAN_REVIEW_REQUIRED` and `production_release_authorized` to `False`. Interactive QA review is planned for the frontend.

## Technology stack

Python; LangGraph; LangChain; Google Gemini via `langchain-google-genai`; Pydantic; PyMuPDF; pandas; python-dotenv; JSON and CSV; unittest; Git and GitHub. Streamlit is a declared dependency for the planned dashboard.

## Current repository layout

```text
agents/              Specialized agents and output schemas
baseline/            Single-agent pipeline and schema
workflow/            LangGraph graph, nodes and state
tools/              Evidence collection, indexing and validation
data/               Synthetic manufacturing records and evaluation cases
evaluation/         Offline development-case and gold validation
evaluation_results/ Saved test and execution records
test_fixtures/      Test fixtures
docs/               Proposal, workflow and technical documentation
main.py             Empty application entry point in audited snapshot
requirements.txt    Python dependencies
test_*.py           Regression and execution scripts
```

The required final layout places the application entry point and dependency file under `project/`. Migration and final launch instructions will be verified after integration. Supporting folders must remain accessible to imports and dataset loaders.

## Setup (current backend snapshot)

Run commands from the repository root. Use a Python environment compatible with the dependencies; the exact tested Python version and dependency versions must be recorded before final submission.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS/Linux, activate using `source .venv/bin/activate` instead.

Create a local `.env` file at the repository root for live Gemini execution:

```dotenv
GOOGLE_API_KEY=your_own_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

The model name shown is the default configured in the source, not a guarantee of provider availability. Set it to a supported model accessible to your account if necessary, and record the actual model used for evaluation. Never commit `.env` or credentials. The repository ignores `.env` files. Live execution requires internet access and a valid Gemini credential; charges or rate limits may apply.

## Usage

The current snapshot exposes backend execution scripts, not a working Streamlit application.

```bash
python test_workflow.py
python test_baseline_live.py
```

Both scripts use a simulated `DEV-001` supplier-change case. The first invokes the multi-agent graph and prints its execution log and final QA report. The second invokes the single-agent baseline and saves a timestamped JSON report in `evaluation_results/`. These are live API executions, not offline regression tests. Inspect workflow status, evidence issues and errors before interpreting results. HTTP 503 errors have occurred in prior testing.

**Frontend launch and screenshots:** pending integration; do not treat the empty `main.py` as a runnable dashboard.

## Offline testing and structural validation

Run the development validators from the repository root:

```bash
python -m evaluation.validate_development_cases
python -m evaluation.validate_gold_answers
```

For an offline regression subset:

```bash
python -m unittest test_workflow_logic test_workflow_validation test_schema_compatibility test_baseline_pipeline
```

Avoid indiscriminate test discovery: some `test_*.py` scripts perform live API calls. The saved full regression report (`evaluation_results/full_regression_102_tests.txt`) records 102 passing tests. This is software-behavior evidence, not AI accuracy. The documentation audit did not rerun the full suite.

## Dataset and evaluation

The controlled dataset contains synthetic manufacturing records and AI-assisted draft test documents: 20 ingredients, eight suppliers, five biscuit products, two production lines and 43 supplier specification documents. There are 32 executable cases: 24 development and eight held-out. Detailed draft reference answers are kept separately from agent inputs.

Evaluation categories: compound ingredient, may contain, translation omission, substitution risk, missing or conflicting data, label mismatch, cross-contact and correct negative.

| Evidence | Current status |
| --- | --- |
| Development case validation | 20 passed, four passed with warnings, zero failed (saved report). |
| Development draft gold validation | 24 structural passes; independent semantic review pending. |
| Held-out cases and draft gold | Prepared; offline validation and independent review pending. |
| Single-agent baseline | Implemented; final comparative evaluation pending. |
| Human baseline | Planned. |
| Automated benchmark runner and metrics | Pending. |

### Planned comparative methodology

Freeze independently reviewed reference answers before held-out evaluation. Run both architectures on identical cases and underlying evidence using the same available model and documented settings. Keep reference answers out of agent prompts. Compare allergen detection, label discrepancies, cross-contact findings, false alerts, execution failures, latency and cost where measurable. Use human reviewers on a defined subset and record their review time and decisions. Define scoring units and treatment of missing evidence, non-exhaustive references and failed runs before benchmarking. Report denominators and limitations alongside results.

**Final benchmark results:** pending genuine execution and independent review. No comparative accuracy or performance advantage is claimed.

## Limitations and safeguards

- Synthetic records do not establish industrial or regulatory validity.
- TXT and text-based PDF extraction are supported; scanned-document OCR is not implemented in the audited snapshot.
- Missing, conflicting or incomplete evidence requires review; evidence validation is not proof of truth.
- Gemini availability, model behavior and API failures can affect execution.
- One recheck cycle limits repeated processing but may leave unresolved issues.
- The prototype cannot replace qualified QA personnel, validated cleaning procedures, laboratory testing or legal review.
- Do not submit confidential supplier or organizer-provided records to external AI services without authorization.

## Documentation

- [Original proposal](docs/Proposal.docx)
- [Workflow documentation](docs/Workflow.md) — expansion pending.
- [Technical details and AI disclosure](docs/PROJECT_DETAILS.md) — expansion pending.
- [Dataset documentation](data/README.md)
- [Held-out review notes](data/cases/HELD_OUT_REVIEW.md)

## Team and acknowledgments

Pocket Rockets – SLIIT. Third-party frameworks and AI services are listed above; full AI-use disclosure and license acknowledgments will be maintained in `docs/PROJECT_DETAILS.md` before submission. Research references and original objectives are recorded in the proposal.
