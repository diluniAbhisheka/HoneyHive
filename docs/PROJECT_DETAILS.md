# HoneyHive — Project Details

**Intelligent Food Quality Assurance | Supplier-to-Label Allergen Change Verification**

## 1. Project objectives

HoneyHive is a supplier-to-label allergen change verification prototype for biscuit manufacturing. It supports quality assurance (QA) personnel when supplier specifications, ingredient substitutions, recipes or production conditions change. Its objectives are to identify affected products, detect inconsistencies in draft allergen declarations, surface potential cross-contact risks, and provide traceable findings for human review. It is not a regulatory certification or production-release system.

The original proposal hypothesized that specialized agents and independent verification could improve reliability relative to a single-agent approach. The implemented prototype tests this hypothesis rather than assuming superiority.

## 2. Implemented functionality

| Capability | Implementation |
| --- | --- |
| Review triggers | Supplier change, substitution, new product, label review and production review |
| Evidence ingestion | Synthetic JSON/CSV manufacturing records, TXT and text-based PDF documents |
| Ingredient intelligence | Confirmed and precautionary allergens, affected recipes and products, introduced/removed allergens and uncertainties |
| Production intelligence | Shared-line exposure, potential cross-contact, cleaning evidence adequacy and recommended actions |
| Independent verification | Expected versus declared allergen profiles, discrepancies, upstream finding checks and targeted recheck requests |
| Traceability | Source IDs, excerpts or structured field/value references, validation reports and execution logs |
| Human QA | Findings inspection, review records and JSON/CSV export; no automatic release |
| Benchmarking | Single-agent comparison, saved raw outputs, offline scoring and dashboard |
| User interface | Eight Streamlit views, live and simulated modes, light/dark appearance |

## 3. Technical architecture

The application is implemented in Python 3.12.10. `project/main.py` launches the Streamlit application using the active Python interpreter and repository root as working directory. The root `main.py` is a convenience launcher. The graph is orchestrated with LangGraph; model calls use LangChain's Google Gemini integration and Pydantic structured outputs.

| Module | Responsibility |
| --- | --- |
| `frontend/app.py`, `frontend/views/` | Assessment wizard, analysis, evidence, risk, QA and benchmark views |
| `frontend/services/backend_adapter.py` | Live execution, upload extraction and explicitly simulated mode |
| `tools/case_evidence.py`, `tools/source_index.py` | Relevant evidence assembly and source registry |
| `agents/ingredient_recipe_agent.py` | Ingredient & Recipe Intelligence Agent |
| `agents/production_risk_agent.py` | Production Risk Intelligence Agent |
| `agents/compliance_verifier_agent.py` | Independent Compliance Verifier Agent |
| `agents/schemas.py` | Typed agent outputs and evidence references |
| `workflow/graph.py`, `workflow/nodes.py`, `workflow/state.py` | Graph routing, state, bounded recheck and final report |
| `tools/evidence_validator.py`, `tools/evidence_coverage.py`, `tools/agent_validation.py` | Reference checks, selected coverage checks and combined validation |
| `baseline/` | Single-agent comparison pipeline |
| `evaluation/` | Case validation, checkpointed benchmark runner and offline scorers |

### 3.1 Agent design and verification

Agent 1 interprets supplier specifications and recipe relationships. Agent 2 uses relevant original production records and Agent 1 findings to assess potential exposure and cleaning evidence. Agent 3 examines original evidence alongside both upstream outputs and validation reports. It can independently identify omissions or contradictions and request a targeted recheck. Independence refers to task separation and evidence access, not a different model provider or statistically independent errors.

The graph permits at most one recheck cycle. A request targeting Agent 1 reruns downstream stages; a request targeting only Agent 2 reruns Agent 2 and the verifier. If both are targeted, Agent 1 takes priority and downstream stages follow. Unresolved requests remain visible. Failures produce an incomplete report rather than silently switching to simulated success. Previous verifier findings retained after failure are preliminary and require reverification.

### 3.2 Evidence integrity

The source index associates original records with identifiers. References are checked for source existence and matching excerpts or structured equality/containment assertions. Coverage checks require selected findings to cite relevant specifications, production lines, cleaning records or labels. These are deterministic checks of reference integrity and selected coverage, not proof of semantic truth or completeness. Missing evidence is recorded explicitly. Reference answers used for evaluation are separate from agent inputs.

### 3.3 Safety boundaries

Every final report requires human QA (`HUMAN_REVIEW_REQUIRED`) and sets `production_release_authorized` to `False`. Shared equipment indicates potential exposure, not confirmed contamination. A PASS cleaning record is not evidence of validated removal of a newly introduced allergen. The prototype cannot replace qualified QA staff, laboratory testing, validated cleaning procedures or jurisdiction-specific legal review.

## 4. Data and evaluation design

The dataset consists of synthetic manufacturing records and AI-assisted case documents: 20 ingredients, eight suppliers, five biscuit products, two production lines and 43 supplier specification documents. There are 24 development cases and eight reserved held-out cases. Categories cover compound ingredients, precautionary declarations, translation omissions, substitution, missing/conflicting data, label mismatch, cross-contact and a correct negative.

The reserved cases are not a blinded external test set. Detailed reference answers remain provisional and have not undergone the planned independent semantic review. The planned human baseline has not been completed. Structural validation is not equivalent to expert verification. The demonstration case DEV-001 is separate from the reserved benchmark.

The comparison uses the same underlying case evidence and Gemini model for both architectures. The single-agent baseline receives the combined task in one model stage; the multi-agent system separates responsibilities and verifies upstream findings. The runner saves raw reports and a manifest with fingerprints and supports checkpointing. Failed executions are retained rather than discarded or replaced with invented outputs.

## 5. Measured results

### 5.1 Original benchmark

Run: `heldout_flashlite_v1`; model: `gemini-3.5-flash-lite`. Both architectures completed all eight reserved cases (16 executions). Metrics below are calculated against provisional reference answers on paired completed cases.

| Metric | Single-agent | Multi-agent |
| --- | ---: | ---: |
| Completed cases | 8/8 | 8/8 |
| Original exact allergen profile accuracy | 10/10 (100%) | 7/10 (70%) |
| Original confirmed allergen precision | 100% | 100% |
| Original confirmed allergen recall | 43/43 (100%) | 29/43 (67.44%) |
| Original F1 | 100% | 80.56% |
| Original confirmed allergen miss rate | 0% | 32.56% |
| Missing-label allergen detection | 6/6 | 6/6 |
| Exact label verification | 10/10 | 10/10 |
| Focal cross-contact detection | 1/1 | 1/1 |
| Evidence-reference validity | 81/96 (84.38%) | 178/190 (93.68%) |
| Selected evidence coverage | 43/59 (72.88%) | 48/69 (69.57%) |
| Mean execution time | 8.01 s | 18.89 s |
| Rechecks | 0 | 0 |

The original multi-agent allergen metrics score Agent 1's upstream affected-product profiles. The miss-rate metric is a confirmed-allergen group omission rate, not a clinical severity measure. Unknown reference profiles are excluded. Precautionary statements and specific nut identities are not scored. Cross-contact reference findings are non-exhaustive; 1/1 does not establish broad risk detection performance. False-alert rate, general verifier error-detection rate, API call counts and cost are unavailable, not zero.

### 5.2 Supplementary final-profile analysis

A post-hoc scorer was added to distinguish upstream profiles from final label-verification expected confirmed allergen profiles. It operates on the saved original outputs without modifying them.

| Metric | Single-agent | Multi-agent |
| --- | ---: | ---: |
| Final exact profile accuracy | 10/10 | 10/10 |
| Final precision / recall / F1 | 100% / 100% / 100% | 100% / 100% / 100% |
| Final confirmed allergen instances recovered | 43/43 detected | 43/43 detected |
| Observed upstream omissions | 0 | 14 |
| Observed omissions recovered by verifier | Not applicable | 14/14 |
| Newly missed instances | 0 | 0 |

All 14 upstream omissions occurred in SCN-004. Agent 1 focused on PRD-004 and missed three additional affected products (PRD-001, PRD-002 and PRD-003). The verifier identified their recipe relationships and included their expected allergen profiles in final label verification. No recheck was requested in this benchmark case; upstream outputs were not reconciled. This is evidence of observed recovery at the final verification stage, not a universal error-detection rate.

### 5.3 Why retain the multi-agent architecture?

The single-agent baseline achieved the same final profile accuracy and was approximately 2.36 times faster. The multi-agent architecture therefore has no demonstrated final accuracy advantage on this benchmark. Its value is an explicit verification stage that can challenge earlier findings, separation of ingredient and production responsibilities, traceable intermediate outputs, and a bounded mechanism for targeted reconsideration. The observed recovery of 14 upstream omissions demonstrates that this verification stage contributed useful findings in one case. Reference validity was 9.31 percentage points higher, although selected evidence coverage was lower. These tradeoffs motivate further evaluation rather than a claim of established superiority.

### 5.4 Additional execution evidence

DEV-001 is a synthetic chocolate-chip specification change introducing hazelnut paste. Saved live execution records show the workflow identifying a missing tree-nut declaration and potential shared-line risks. A separate Gemini 2.5 Flash execution exercised a naturally requested targeted recheck. These demonstrations are separate from the reserved benchmark. Earlier API failures (including service and quota errors) are retained in execution records; they must not be represented as successful evaluations. The error-injection record concerns deliberately corrupted upstream fixtures, not naturally occurring benchmark errors.

### 5.5 Reproducibility

From the repository root, with a configured Gemini credential for live execution:

```bash
python -m evaluation.run_benchmark --split held_out --model gemini-3.5-flash-lite --run-name heldout_flashlite_v1
python -m evaluation.score_benchmark --run-name heldout_flashlite_v1
python -m evaluation.score_verifier --run-name heldout_flashlite_v1
```

The existing run name identifies the preserved checkpointed run; use a new run name for a new experiment. Offline scoring uses saved results and does not require new model calls. Model availability and outputs can vary. See `evaluation_results/benchmark_runs/heldout_flashlite_v1/` for manifest, raw results, individual reports, `benchmark_summary.json` and `benchmark_verifier_summary.json`.

## 6. Software verification and deployment

Recorded regression suites comprise 120 backend tests, 32 frontend tests, three original scoring tests and nine supplementary scoring tests (164 distinct tests across separate runs, not a single combined run). The frontend suite also passed in a freshly installed Python 3.12.10 verification environment, and `pip check` reported no broken requirements. A prior temporary installation contained incompatible Python 3.14 wheels; a fresh installation resolved the tested import and regression failures. Clean-environment visual launcher confirmation remains to be recorded. These tests establish software behavior, not model accuracy or food safety.

Install using `python -m pip install -r project/requirements.txt`; use `project/requirements-dev.txt` for tests. Configure a local `.env` with `GOOGLE_API_KEY` and `GEMINI_MODEL` for live execution. Launch with `python project/main.py`. See the root README for detailed instructions. The simulated mode is clearly distinguished from live execution and must not be counted as benchmark evidence.

## 7. Third-party components and AI-use disclosure

### 7.1 Direct dependencies

| Component | Recorded version | Role |
| --- | --- | --- |
| Python | 3.12.10 | Runtime |
| pandas | 3.1.1 | Tabular data processing |
| python-dotenv | 1.2.4 | Local configuration |
| Pydantic | 2.14.4 | Structured output schemas |
| PyMuPDF | 2.1 | Text-based PDF extraction |
| LangChain | 1.5.2 | Model integration |
| LangGraph | 1.2.24 | Agent orchestration |
| langchain-google-genai | 4.5.2 | Gemini API integration |
| Streamlit | 1.67.0 | User interface |
| pytest | 9.2.0 | Development testing |

Python standard-library modules, Git/GitHub and transitive dependencies are also used. The installed dependency snapshot is in `evaluation_results/tested_environment.txt`. Third-party components remain subject to their respective licenses and service terms. Before distribution or deployment, maintainers must verify applicable license notices and distribution permissions, including PyMuPDF's licensing requirements; this document does not certify license compliance.

### 7.2 AI models, services and development tools

| Tool or model | Disclosed use |
| --- | --- |
| Google Gemini API via LangChain | Live structured agent reasoning and single-agent comparison |
| `gemini-3.5-flash-lite` | Completed reserved benchmark and configured default |
| `gemini-2.5-flash` | Earlier live demonstrations, baseline and recheck experiments; interrupted reserved run |
| `gemini-2.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.5-flash`, `gemini-3.6-flash` | Availability probes; not the completed reserved benchmark model |
| OpenAI ChatGPT | AI-assisted design, implementation/code generation, debugging, synthetic evidence and provisional reference-answer preparation, evaluation scripts, and technical documentation |
| Google Antigravity | AI-assisted software development and implementation support using Gemini 4 Neon (Low), as reported by the contributors; official model spelling to be confirmed. |
| Anthropic Claude | AI-assisted project development; exact model version not recorded. |

Google Gemini API is the runtime inference service. ChatGPT, Google Antigravity and Claude were used for development assistance. The list reflects the tools disclosed by the contributors; any additional tools used in future iterations should also be declared. AI-assisted draft reference answers are not independently reviewed gold labels. Contributors and maintainers are responsible for reviewing generated code, documentation, outputs, licensing and originality. Do not submit confidential organizational or supplier records to external AI services without authorization. Credentials must not be committed.

## 8. Limitations and next steps

- Complete independent semantic review of reference answers and the planned human comparison before making validated performance claims.
- Evaluate a larger, representative, independently held-out dataset, including repeated runs and real manufacturing evidence with permission.
- Improve affected-product completeness, upstream/final reconciliation and evidence coverage; evaluate whether rechecks reliably resolve contradictions.
- Measure false alerts, broader cross-contact performance, latency variability and actual API costs.
- Add scanned-document OCR and stronger document provenance if required; the current prototype supports text extraction only.
- Validate applicable allergen labeling requirements and cleaning procedures with qualified experts before any operational deployment.

The prototype demonstrates a traceable, verification-oriented AI workflow for human QA. It does not establish industrial readiness, legal compliance, absence of contamination or authorization to release products.
