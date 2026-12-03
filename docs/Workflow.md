# HoneyHive — Workflow and Implementation

**Intelligent Food Quality Assurance | Supplier-to-Label Allergen Change Verification**

## 1. Purpose and boundaries

HoneyHive is a decision-support prototype for supplier-to-label allergen change verification in biscuit manufacturing. It connects supplier specifications, recipes, draft labels, shared production lines and cleaning records to identify discrepancies and potential cross-contact risks. It does not certify regulatory compliance, confirm absence of contamination or authorize production release.

## 2. End-to-end process

```mermaid
flowchart TD
    U[QA user: select mode and create assessment] --> M{Execution mode}
    M -->|Simulated| S[Load clearly identified demonstration fixture]
    M -->|Live| A[Collect case evidence and index sources]
    A --> B[Agent 1: Ingredient and Recipe Intelligence]
    B --> C[Agent 2: Production Risk Intelligence]
    C --> D[Agent 3: Independent Compliance Verifier]
    D --> E{Recheck requested and budget available?}
    E -->|Yes| R[Prepare targeted instructions]
    R -->|Agent 1 target| B
    R -->|Agent 2 target| C
    E -->|No| F[Construct final report]
    A -. Failure .-> F
    B -. Failure .-> F
    C -. Failure .-> F
    D -. Failure .-> F
    S --> Q[Display findings and evidence]
    F --> Q
    Q --> H[Mandatory human QA review and export]
```

The live path uses LangGraph. The simulated path displays demonstration data and is not a live model execution. Evidence-reference and coverage checks run after each successful agent output. Human review takes place in the frontend, outside the graph.

## 3. Assessment inputs and evidence collection

The backend supports five review triggers: `supplier_change`, `substitution`, `new_product`, `label_review` and `production_review`. A case identifies the relevant ingredient, product or production context and may supply proposed specifications, draft labels or other case-specific overrides. The interface supports sample assessments and uploaded TXT or text-based PDF evidence; scanned-document OCR is not implemented.

`tools/case_evidence.py` assembles relevant original records, including baseline and proposed recipes, supplier documents, allergen reference data, labels, substitution rules, production lines, shared-line products and cleaning records. Missing evidence is recorded rather than assumed to be safe. `tools/source_index.py` registers source identifiers for subsequent reference checks. Benchmark reference answers are separate from agent inputs.

## 4. Agent responsibilities

| Stage | Inputs | Outputs |
| --- | --- | --- |
| Ingredient & Recipe Intelligence | Relevant original specifications, ingredients, recipes, products and case context | Confirmed and precautionary allergens, affected products, introduced or removed allergens, substitution concerns and uncertainties |
| Production Risk Intelligence | Relevant original production evidence and Agent 1 findings | Production-line impacts, potential cross-contact risks, cleaning assessments, actions and missing evidence |
| Independent Compliance Verifier | Original case evidence, upstream findings and validation reports | Expected versus declared allergen profiles, label discrepancies, verification of upstream findings, additional findings, targeted recheck requests and recommended actions |

The agents use structured Pydantic output schemas and Gemini through LangChain. The verifier is independent in its assigned task and access to original evidence, not an independent model provider or human auditor. All agents may share correlated model errors.

## 5. Evidence validation

`tools/evidence_validator.py` checks whether a cited source exists and whether its excerpt or structured field/value assertion matches the indexed record. Structured references support equality and containment checks. `tools/evidence_coverage.py` checks selected required links between findings and their relevant specification, production line, cleaning record or label. `tools/agent_validation.py` combines these checks and records validation outcomes.

These checks improve inspectability but do not establish semantic correctness, completeness, regulatory compliance or food safety. A valid citation can still support an incorrect interpretation. Coverage checks are selective rather than exhaustive. Validation issues remain visible in the final report and do not automatically trigger a recheck unless the verifier requests one.

## 6. Bounded recheck and failure handling

`workflow/graph.py` defines conditional routing; `workflow/nodes.py` implements the stages. The recheck budget is one cycle (`MAX_RECHECKS = 1`). If Agent 3 requests a recheck, instructions are grouped by target agent. If both upstream agents are targeted, Agent 1 runs first, followed by Agent 2 and Agent 3. If only Agent 2 is targeted, Agent 1 is not rerun. Remaining requests after the budget is exhausted are reported for human follow-up.

A failed evidence collection or agent execution routes to the final report. A failed workflow is marked `FAILED`, with `FINAL_VERIFICATION_INCOMPLETE` and `VALIDATION_INCOMPLETE`. If a previous successful verifier result is retained after failure, it is explicitly preliminary and requires reverification. Otherwise findings may be unavailable. Successful execution is not equivalent to a safe product or a correct assessment.

## 7. Final report and human QA

The final report includes label verifications, discrepancies, recommendations, missing evidence, uncertainties, upstream outputs, validation reports and history, unresolved requests, execution logs and errors. Evidence validation is distinguished from workflow completion. The report always sets:

- `review_status = HUMAN_REVIEW_REQUIRED`
- `production_release_authorized = False`

The Streamlit interface provides Overview, New Assessment, AI Agent Analysis, Risk Assessment, Evidence Centre, Human QA, Benchmarking and About views. The QA reviewer can inspect findings and evidence and export review records. Human review in the prototype is not a production authorization mechanism. A cleaning record marked PASS is not proof of effective allergen removal, and shared equipment alone does not establish confirmed contamination.

## 8. Worked example — DEV-001

A simulated supplier specification revision for chocolate chips introduces hazelnut paste. The ingredient is used in Choco Crunch, whose draft label does not declare tree nuts. The workflow identifies the changed allergen, checks the affected recipe and draft label, examines shared production-line exposure and assesses whether cleaning evidence is sufficient. The verifier compares these findings against original records. Potential cross-contact and label discrepancies are escalated to human QA rather than automatically resolved. DEV-001 is a demonstration/smoke case, separate from the eight reserved benchmark cases.

## 9. Comparative evaluation workflow

```mermaid
flowchart LR
    A[Same reserved synthetic cases and underlying evidence] --> B[Single-agent baseline]
    A --> C[Three-agent workflow]
    B --> D[Save raw reports]
    C --> D
    D --> E[Offline scoring against provisional reference answers]
    E --> F[Original metrics]
    E --> G[Supplementary final-profile and verifier recovery analysis]
    F --> H[Benchmark dashboard]
    G --> H
```

Both architectures completed eight reserved synthetic cases using `gemini-3.5-flash-lite`. The original scoring compares the multi-agent upstream allergen profiles with the single-agent output; supplementary scoring compares final label-verification profiles. These are distinct scoring stages.

| Observed metric | Single agent | Multi-agent |
| --- | ---: | ---: |
| Initial allergen recall | 100% | 67.44% |
| Final allergen-profile recall | 100% | 100% |
| Final exact profile accuracy | 100% | 100% |
| Evidence-reference validity | 84.38% | 93.68% |
| Evidence coverage | 72.88% | 69.57% |
| Mean execution time | 8.01 s | 18.89 s |

In SCN-004, the upstream multi-agent stage omitted 14 allergen instances across three affected products. The verifier recovered all 14 in its final label profiles (29/43 upstream to 43/43 final across the benchmark). This was a post-hoc supplementary analysis of saved reports, not a new run. The upstream outputs were not repaired in that case and no recheck was requested. A separate live demonstration exercised targeted rechecking.

The multi-agent design therefore offers explicit error detection, traceability and a bounded correction mechanism. It did not outperform the single agent in final allergen recall on this benchmark, had lower measured evidence coverage and required more time. The eight cases are synthetic and reserved, not independently blinded; reference answers remain provisional, independent semantic review and human baseline are incomplete. The results do not establish general superiority or industrial safety.

## 10. Implementation map and execution

| Path | Responsibility |
| --- | --- |
| `project/main.py` | Application launcher |
| `frontend/` | Streamlit assessment, evidence, QA and benchmarking interface |
| `frontend/services/backend_adapter.py` | Live/simulated execution and upload handling |
| `tools/` | Evidence collection, indexing and validation |
| `agents/` | Specialized prompts, model calls and schemas |
| `workflow/` | Typed state, nodes and conditional graph |
| `baseline/` | Single-agent comparison pipeline |
| `data/` | Synthetic records, cases and separate reference answers |
| `evaluation/` | Benchmark runner, scoring and offline tests |
| `evaluation_results/benchmark_runs/heldout_flashlite_v1/` | Saved comparative reports and summaries |

From the repository root, using Python 3.12.10 and the installed dependencies:

```bash
python project/main.py
```

For live execution configure a local `.env` with your own Gemini credential; do not commit secrets. For offline analysis of existing benchmark reports:

```bash
python -m evaluation.score_benchmark --run-name heldout_flashlite_v1
python -m evaluation.score_verifier --run-name heldout_flashlite_v1
python -m pytest frontend/tests -v
```

The scoring commands use saved reports rather than making new model calls. See the root README for setup and `PROJECT_DETAILS.md` for technical details and AI-use disclosure.
