"""5-step New Assessment Wizard for AllerGuard AI."""

from __future__ import annotations

import html
import streamlit as st
from frontend.theme import theme_color

from frontend.components.status_indicators import render_simulated_banner
from frontend.theme import render_html
from frontend.services.backend_adapter import (
    run_assessment,
    validate_and_extract_upload,
    check_backend_readiness,
)
from frontend.services.mock_service import (
    get_default_dev001_case,
    load_reference_data,
)

TRIGGER_OPTIONS = [
    {
        "id": "supplier_change",
        "title": "Supplier Specification Change",
        "icon": ":material/description:",
        "desc": "Evaluate updated supplier ingredient specifications against baseline recipes and labels.",
    },
    {
        "id": "substitution",
        "title": "Ingredient Substitution",
        "icon": ":material/swap_horiz:",
        "desc": "Assess allergen and shared-line impacts when replacing one ingredient with another.",
    },
    {
        "id": "new_product",
        "title": "New Product Introduction",
        "icon": ":material/new_releases:",
        "desc": "Verify proposed recipe allergens, draft label declarations, and line compatibility.",
    },
    {
        "id": "label_review",
        "title": "Label Review",
        "icon": ":material/fact_check:",
        "desc": "Audit a proposed or existing product label against baseline recipe allergen evidence.",
    },
    {
        "id": "production_review",
        "title": "Production Review",
        "icon": ":material/precision_manufacturing:",
        "desc": "Inspect shared production line cross-contact exposure and cleaning verification records.",
    },
]

STEPS = [
    "1. Change Trigger",
    "2. Configure Case",
    "3. Upload Documents",
    "4. Review Inputs",
    "5. Run Assessment",
]


def _init_wizard_state() -> None:
    if "wizard_step" not in st.session_state:
        st.session_state["wizard_step"] = 1
    if "wizard_data" not in st.session_state:
        st.session_state["wizard_data"] = {
            "case_id": "CASE-NEW-001",
            "trigger_type": "supplier_change",
            "product_id": "PRD-002",
            "product_name": "Choco Crunch",
            "ingredient_id": "ING-007",
            "substitute_id": "",
            "production_line_id": "LINE-001",
            "recipe_ingredient_ids": [],
            "draft_label_text": "Wheat, Milk, Egg, Soy",
            "draft_declared_allergen_ids": ["ALG-001", "ALG-002", "ALG-003", "ALG-004"],
            "case_description": "",
            "old_spec_upload": None,
            "new_spec_upload": None,
            "supporting_uploads": [],
            "sim_scenario": "DEV-001",
        }


def _render_stepper(current_step: int) -> None:
    parts = ['<div class="ag-stepper">']
    for idx, label in enumerate(STEPS, start=1):
        cls = "ag-step"
        if idx == current_step:
            cls += " ag-step-active"
        elif idx < current_step:
            cls += " ag-step-done"
        parts.append(f'<div class="{cls}">{html.escape(label)}</div>')
    parts.append("</div>")
    render_html("".join(parts))


def _render_step1(wdata: dict) -> None:
    st.subheader("Step 1: Select Change Trigger")
    st.caption("Choose the manufacturing change event that initiated this allergen verification.")

    cols = st.columns(3)
    for idx, trig in enumerate(TRIGGER_OPTIONS):
        with cols[idx % 3]:
            selected = wdata.get("trigger_type") == trig["id"]
            border_color = theme_color("#2DD4BF") if selected else theme_color("#253349")
            bg = "rgba(45, 212, 191, 0.08)" if selected else theme_color("#131E30")
            render_html(
                f"""
                <div style="background:{bg}; border:1px solid {border_color}; border-radius:10px;
                            padding:0.85rem 1rem; margin-bottom:0.4rem; min-height:112px;">
                    <div style="font-weight:600; color:var(--ag-text); font-size:0.94rem;">
                        {html.escape(trig['title'])}
                    </div>
                    <div style="font-size:0.80rem; color:var(--ag-text-muted); margin-top:0.35rem;">
                        {html.escape(trig['desc'])}
                    </div>
                </div>
                """
            )
            if st.button(
                "Selected" if selected else "Select",
                key=f"wiz_trig_{trig['id']}",
                icon=trig["icon"],
                type="primary" if selected else "secondary",
                use_container_width=True,
            ):
                wdata["trigger_type"] = trig["id"]
                st.rerun()

    st.markdown("---")
    c_load, _, c_next = st.columns([1.8, 2.5, 1.2])
    with c_load:
        if st.button("Load DEV-001 Sample Case", key="wiz_load_sample", use_container_width=True):
            dev = get_default_dev001_case()
            wdata.update(
                {
                    "case_id": dev["case_id"],
                    "trigger_type": dev["trigger_type"],
                    "product_id": dev["product_id"],
                    "ingredient_id": dev["ingredient_id"],
                    "draft_label_text": dev["draft_labels"]["PRD-002"]["display_text"],
                    "draft_declared_allergen_ids": dev["draft_labels"]["PRD-002"]["declared_allergen_ids"],
                    "case_description": "DEV-001: Supplier specification update for Chocolate Chips (ING-007 v1 -> v2).",
                }
            )
            st.success("Loaded DEV-001 parameters.")
    with c_next:
        if st.button("Next: Configure Case", key="wiz_s1_next", type="primary", use_container_width=True):
            st.session_state["wizard_step"] = 2
            st.rerun()


def _render_step2(wdata: dict, ref: dict) -> None:
    trigger = wdata["trigger_type"]
    st.subheader(f"Step 2: Configure Assessment ({trigger.replace('_', ' ').title()})")

    products = ref.get("products", [])
    ingredients = ref.get("ingredients", [])
    suppliers = ref.get("supplier_map", {})
    lines = ref.get("production_lines", [])
    allergens = ref.get("allergens", [])

    prod_ids = [p["product_id"] for p in products]
    prod_labels = {p["product_id"]: f"{p['product_id']} — {p['product_name']}" for p in products}
    ing_ids = [i["ingredient_id"] for i in ingredients]
    ing_labels = {i["ingredient_id"]: f"{i['ingredient_id']} — {i['ingredient_name']}" for i in ingredients}
    line_ids = [ln["production_line_id"] for ln in lines]
    line_labels = {ln["production_line_id"]: f"{ln['production_line_id']} — {ln['name']}" for ln in lines}
    alg_ids = [a["allergen_id"] for a in allergens]
    alg_labels = {a["allergen_id"]: f"{a['allergen_id']} ({a['name']})" for a in allergens}

    wdata["case_id"] = st.text_input(
        "Assessment / Case ID *",
        value=wdata.get("case_id", "CASE-NEW-001"),
        key="wiz_case_id_input",
    ).strip()

    if trigger == "supplier_change":
        c1, c2 = st.columns(2)
        with c1:
            idx_ing = ing_ids.index(wdata["ingredient_id"]) if wdata.get("ingredient_id") in ing_ids else 0
            wdata["ingredient_id"] = st.selectbox(
                "Changed Ingredient *",
                options=ing_ids,
                index=idx_ing,
                format_func=lambda x: ing_labels.get(x, x),
                key="wiz_sc_ing",
            )
            ing_rec = ref["ingredient_map"].get(wdata["ingredient_id"], {})
            sup_rec = suppliers.get(ing_rec.get("supplier_id", ""), {})
            st.text_input(
                "Associated Supplier (from repository)",
                value=f"{sup_rec.get('supplier_id', 'N/A')} — {sup_rec.get('supplier_name', 'Unknown')}",
                disabled=True,
                key="wiz_sc_sup_ro",
            )
        with c2:
            idx_p = prod_ids.index(wdata["product_id"]) if wdata.get("product_id") in prod_ids else 0
            wdata["product_id"] = st.selectbox(
                "Primary Affected Product",
                options=prod_ids,
                index=idx_p,
                format_func=lambda x: prod_labels.get(x, x),
                key="wiz_sc_prod",
            )
            wdata["draft_declared_allergen_ids"] = st.multiselect(
                "Draft Label Declared Allergens",
                options=alg_ids,
                default=[a for a in wdata.get("draft_declared_allergen_ids", []) if a in alg_ids],
                format_func=lambda x: alg_labels.get(x, x),
                key="wiz_sc_alg",
            )

    elif trigger == "substitution":
        c1, c2 = st.columns(2)
        with c1:
            idx_p = prod_ids.index(wdata["product_id"]) if wdata.get("product_id") in prod_ids else 0
            wdata["product_id"] = st.selectbox(
                "Target Product *",
                options=prod_ids,
                index=idx_p,
                format_func=lambda x: prod_labels.get(x, x),
                key="wiz_sub_prod",
            )
            idx_prev = ing_ids.index(wdata["ingredient_id"]) if wdata.get("ingredient_id") in ing_ids else 0
            wdata["ingredient_id"] = st.selectbox(
                "Previous Ingredient *",
                options=ing_ids,
                index=idx_prev,
                format_func=lambda x: ing_labels.get(x, x),
                key="wiz_sub_prev",
            )
        with c2:
            idx_rep = ing_ids.index(wdata["substitute_id"]) if wdata.get("substitute_id") in ing_ids else 0
            wdata["substitute_id"] = st.selectbox(
                "Replacement Ingredient *",
                options=ing_ids,
                index=idx_rep,
                format_func=lambda x: ing_labels.get(x, x),
                key="wiz_sub_rep",
            )
            wdata["draft_declared_allergen_ids"] = st.multiselect(
                "Draft Label Declared Allergens",
                options=alg_ids,
                default=[a for a in wdata.get("draft_declared_allergen_ids", []) if a in alg_ids],
                format_func=lambda x: alg_labels.get(x, x),
                key="wiz_sub_alg",
            )

    elif trigger == "new_product":
        c1, c2 = st.columns(2)
        with c1:
            wdata["product_id"] = st.text_input(
                "New Product ID *",
                value=wdata.get("product_id", "PRD-NEW-001"),
                key="wiz_np_pid",
            ).strip()
            wdata["product_name"] = st.text_input(
                "New Product Name *",
                value=wdata.get("product_name", "New Biscuit SKU"),
                key="wiz_np_pname",
            ).strip()
        with c2:
            idx_ln = line_ids.index(wdata["production_line_id"]) if wdata.get("production_line_id") in line_ids else 0
            wdata["production_line_id"] = st.selectbox(
                "Assigned Production Line *",
                options=line_ids,
                index=idx_ln,
                format_func=lambda x: line_labels.get(x, x),
                key="wiz_np_line",
            )
            wdata["recipe_ingredient_ids"] = st.multiselect(
                "Proposed Recipe Ingredients *",
                options=ing_ids,
                default=[i for i in wdata.get("recipe_ingredient_ids", []) if i in ing_ids],
                format_func=lambda x: ing_labels.get(x, x),
                key="wiz_np_ings",
            )
        wdata["draft_declared_allergen_ids"] = st.multiselect(
            "Proposed Draft Label Declared Allergens",
            options=alg_ids,
            default=[a for a in wdata.get("draft_declared_allergen_ids", []) if a in alg_ids],
            format_func=lambda x: alg_labels.get(x, x),
            key="wiz_np_alg",
        )

    elif trigger == "label_review":
        c1, c2 = st.columns(2)
        with c1:
            idx_p = prod_ids.index(wdata["product_id"]) if wdata.get("product_id") in prod_ids else 0
            wdata["product_id"] = st.selectbox(
                "Product Under Label Review *",
                options=prod_ids,
                index=idx_p,
                format_func=lambda x: prod_labels.get(x, x),
                key="wiz_lr_prod",
            )
        with c2:
            wdata["draft_declared_allergen_ids"] = st.multiselect(
                "Draft Label Declared Allergens *",
                options=alg_ids,
                default=[a for a in wdata.get("draft_declared_allergen_ids", []) if a in alg_ids],
                format_func=lambda x: alg_labels.get(x, x),
                key="wiz_lr_alg",
            )

    elif trigger == "production_review":
        c1, c2 = st.columns(2)
        with c1:
            idx_p = prod_ids.index(wdata["product_id"]) if wdata.get("product_id") in prod_ids else 0
            wdata["product_id"] = st.selectbox(
                "Target Product *",
                options=prod_ids,
                index=idx_p,
                format_func=lambda x: prod_labels.get(x, x),
                key="wiz_pr_prod",
            )
        with c2:
            idx_ln = line_ids.index(wdata["production_line_id"]) if wdata.get("production_line_id") in line_ids else 0
            wdata["production_line_id"] = st.selectbox(
                "Production Line *",
                options=line_ids,
                index=idx_ln,
                format_func=lambda x: line_labels.get(x, x),
                key="wiz_pr_line",
            )

    if trigger != "production_review":
        wdata["draft_label_text"] = st.text_input(
            "Draft Label Allergen Statement Text",
            value=wdata.get("draft_label_text", ""),
            key="wiz_draft_text",
        )

    wdata["case_description"] = st.text_area(
        "Case Description / Change Notes",
        value=wdata.get("case_description", ""),
        height=80,
        key="wiz_case_desc",
    )

    # Validation check
    errors = []
    if not wdata["case_id"]:
        errors.append("Assessment / Case ID is required.")
    if trigger == "substitution" and wdata.get("ingredient_id") == wdata.get("substitute_id"):
        errors.append("Previous and replacement ingredients must be different.")
    if trigger == "new_product" and not wdata.get("recipe_ingredient_ids"):
        errors.append("Select at least one proposed recipe ingredient for a new product.")

    for err in errors:
        st.error(err)

    st.markdown("---")
    c_back, _, c_next = st.columns([1.2, 3.2, 1.2])
    with c_back:
        if st.button("Back", key="wiz_s2_back", use_container_width=True):
            st.session_state["wizard_step"] = 1
            st.rerun()
    with c_next:
        if st.button(
            "Next: Upload Documents",
            key="wiz_s2_next",
            type="primary",
            disabled=bool(errors),
            use_container_width=True,
        ):
            st.session_state["wizard_step"] = 3
            st.rerun()


def _render_upload_slot(label: str, key: str, existing: dict | None) -> dict | None:
    uploaded = st.file_uploader(
        label,
        type=None,
        key=key,
        help="Supported formats: .txt and text-based .pdf (max 5 MB). Scanned PDFs / OCR are not supported.",
    )
    if uploaded is not None:
        parsed = validate_and_extract_upload(uploaded)
        if not parsed.get("valid"):
            st.error(parsed.get("error", "Invalid file."))
            return {"valid": False}
        st.success(
            f"Validated: {parsed['filename']} ({parsed['size_bytes']:,} bytes)"
        )
        with st.expander(f"Preview: {parsed['filename']}"):
            st.code(parsed.get("preview", ""), language="text")
        return parsed
    return None


def _render_step3(wdata: dict) -> None:
    st.subheader("Step 3: Upload Supplier Specifications & Supporting Documents")
    st.caption(
        "Supports UTF-8/text (.txt) and text-based PDF (.pdf) documents up to 5 MB. "
        "Scanned image PDFs (OCR) are not supported. Uploaded files are kept in session memory only."
    )

    c1, c2 = st.columns(2)
    with c1:
        wdata["old_spec_upload"] = _render_upload_slot(
            "Previous Supplier Specification (.txt / text .pdf)",
            "wiz_up_old",
            wdata.get("old_spec_upload"),
        )
    with c2:
        wdata["new_spec_upload"] = _render_upload_slot(
            "Updated Supplier Specification (.txt / text .pdf)",
            "wiz_up_new",
            wdata.get("new_spec_upload"),
        )

    supp_files = st.file_uploader(
        "Optional Supporting Documents (.txt / text .pdf)",
        type=None,
        accept_multiple_files=True,
        key="wiz_up_supp",
    )
    valid_supp = []
    invalid_supp = False
    for sf in supp_files or []:
        parsed = validate_and_extract_upload(sf)
        if parsed.get("valid"):
            valid_supp.append(parsed)
            st.success(
                f"Validated supporting doc: "
                f"{parsed['filename']} "
                f"({parsed['size_bytes']:,} bytes)"
            )
        else:
            invalid_supp = True
            st.error(
                parsed.get(
                    "error",
                    "Unsupported supporting file."
                )
            )
    wdata["supporting_uploads"] = valid_supp
    wdata["invalid_supporting_uploads"] = invalid_supp

    st.markdown("---")
    c_back, _, c_next = st.columns([1.2, 3.2, 1.2])
    with c_back:
        if st.button("Back", key="wiz_s3_back", use_container_width=True):
            st.session_state["wizard_step"] = 2
            st.rerun()
    with c_next:
        if st.button("Next: Review Inputs", key="wiz_s3_next", type="primary", use_container_width=True):
            st.session_state["wizard_step"] = 4
            st.rerun()


def _render_step4(wdata: dict) -> None:
    st.subheader("Step 4: Review Assessment Configuration")
    st.caption("Verify all inputs before running the assessment. Use the edit buttons to make corrections.")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Case & Trigger Details**")
        st.write(f"- **Case ID:** `{wdata.get('case_id')}`")
        st.write(f"- **Trigger Type:** `{wdata.get('trigger_type')}`")
        st.write(f"- **Product ID:** `{wdata.get('product_id') or 'N/A'}`")
        if wdata.get("trigger_type") in ("supplier_change", "substitution"):
            st.write(f"- **Ingredient ID:** `{wdata.get('ingredient_id') or 'N/A'}`")
        if wdata.get("trigger_type") == "substitution":
            st.write(f"- **Replacement ID:** `{wdata.get('substitute_id') or 'N/A'}`")
        if wdata.get("trigger_type") in ("new_product", "production_review"):
            st.write(f"- **Production Line:** `{wdata.get('production_line_id') or 'N/A'}`")
        st.write(f"- **Draft Label Allergens:** `{', '.join(wdata.get('draft_declared_allergen_ids', [])) or 'None'}`")
        if st.button("Edit Configuration", key="wiz_edit_cfg"):
            st.session_state["wizard_step"] = 2
            st.rerun()

    with c2:
        st.markdown("**Uploaded Documents**")
        old_u = wdata.get("old_spec_upload")
        new_u = wdata.get("new_spec_upload")
        supp_u = wdata.get("supporting_uploads", [])
        st.write(
            f"- **Previous Spec:** {old_u['filename']} ({old_u['size_bytes']:,} bytes)"
            if old_u and old_u.get("valid")
            else "- **Previous Spec:** None uploaded (will use repository fixture in Simulated Mode)"
        )
        st.write(
            f"- **Updated Spec:** {new_u['filename']} ({new_u['size_bytes']:,} bytes)"
            if new_u and new_u.get("valid")
            else "- **Updated Spec:** None uploaded (will use repository fixture in Simulated Mode)"
        )
        st.write(f"- **Supporting Docs:** {len(supp_u)} file(s)")
        if st.button("Edit Documents", key="wiz_edit_docs"):
            st.session_state["wizard_step"] = 3
            st.rerun()

    st.markdown("---")
    c_back, _, c_next = st.columns([1.2, 3.2, 1.2])
    with c_back:
        if st.button("Back", key="wiz_s4_back", use_container_width=True):
            st.session_state["wizard_step"] = 3
            st.rerun()
    with c_next:
        if st.button("Next: Run Assessment", key="wiz_s4_next", type="primary", use_container_width=True):
            st.session_state["wizard_step"] = 5
            st.rerun()


def _build_case_payload(wdata: dict) -> dict:
    uploaded_docs = []
    for role, slot in [("previous", wdata.get("old_spec_upload")), ("proposed", wdata.get("new_spec_upload"))]:
        if slot and slot.get("valid"):
            uploaded_docs.append(
                {
                    "document_id": slot["filename"],
                    "role": role,
                    "size_bytes": slot["size_bytes"],
                    "text": slot["text"],
                }
            )
    for supp in wdata.get("supporting_uploads", []):
        if supp.get("valid"):
            uploaded_docs.append(
                {
                    "document_id": supp["filename"],
                    "role": "supporting",
                    "size_bytes": supp["size_bytes"],
                    "text": supp["text"],
                }
            )

    pid = wdata.get("product_id") or "PRD-002"
    payload = {
        "case_id": wdata.get("case_id") or "CASE-NEW-001",
        "trigger_type": wdata.get("trigger_type", "supplier_change"),
        "product_id": pid,
        "product_name": wdata.get("product_name") or pid,
        "ingredient_id": wdata.get("ingredient_id"),
        "substitute_id": wdata.get("substitute_id"),
        "production_line_id": wdata.get("production_line_id"),
        "recipe_ingredient_ids": wdata.get("recipe_ingredient_ids", []),
        "description": wdata.get("case_description", ""),
        "draft_labels": {
            pid: {
                "label_id": f"LBL-{pid}-DRAFT",
                "product_id": pid,
                "version": "2.0",
                "declared_allergen_ids": wdata.get("draft_declared_allergen_ids", []),
                "display_text": wdata.get("draft_label_text", ""),
                "status": "DRAFT",
            }
        },
        "uploaded_documents": uploaded_docs,
    }
    if (
        wdata.get("case_id") == "DEV-001"
        and wdata.get("trigger_type") == "supplier_change"
        and wdata.get("ingredient_id") == "ING-007"
        and pid == "PRD-002"
        and not uploaded_docs
    ):
        payload["old_specification"] = (
            "SUP-005_ING-007_v1.txt"
        )
        payload["new_specification"] = (
            "SUP-005_ING-007_v2.txt"
        )

    trigger = payload["trigger_type"]
    if trigger not in ("supplier_change", "substitution"):
        payload.pop("ingredient_id", None)
    if trigger != "substitution":
        payload.pop("substitute_id", None)
    if trigger != "new_product":
        payload.pop("recipe_ingredient_ids", None)

    return payload


def _render_step5(wdata: dict) -> None:
    st.subheader("Step 5: Execute Allergen Verification Assessment")

    with st.expander("Simulated Scenario Selector (For Demo & QA Edge-Case Testing)"):
        wdata["sim_scenario"] = st.selectbox(
            "Select Simulated Fixture Outcome",
            options=["DEV-001", "RECHECK_CYCLE", "AGENT_FAILED", "EMPTY_FINDINGS"],
            index=["DEV-001", "RECHECK_CYCLE", "AGENT_FAILED", "EMPTY_FINDINGS"].index(
                wdata.get("sim_scenario", "DEV-001")
            ),
            help="Controls which pre-recorded/simulated workflow outcome is demonstrated.",
            key="wiz_sim_scenario",
        )

    is_running = st.session_state.get("is_submitting_assessment", False)

    c1, c2 = st.columns(2)
    with c1:
        if st.button(
            "Run Simulated Assessment",
            key="wiz_run_sim_btn",
            type="primary",
            icon=":material/play_circle:",
            disabled=is_running,
            use_container_width=True,
        ):
            st.session_state["is_submitting_assessment"] = True
            try:
                payload = _build_case_payload(wdata)
                with st.spinner("Running simulated multi-agent verification..."):
                    result = run_assessment(
                        payload,
                        mode="SIMULATED",
                        sim_scenario=wdata.get("sim_scenario", "DEV-001"),
                    )
                st.session_state["active_assessment"] = payload
                st.session_state["assessment_result"] = result
                st.session_state["qa_review"] = {
                    "decision": "Review pending",
                    "reviewer_name": "",
                    "comments": "",
                    "timestamp": "",
                }
            finally:
                st.session_state["is_submitting_assessment"] = False

            st.success(
                f"Simulated assessment completed for `{payload['case_id']}` "
                f"(Fixture: {result.get('fixture_source')})."
            )
            if result.get("custom_inputs_not_analyzed"):
                st.info(
                    "Note: Custom uploaded documents were validated and stored in session state, "
                    "but Simulated Mode displays fixture findings rather than live Gemini analysis."
                )

    with c2:
        readiness = check_backend_readiness()
        live_available = readiness.get(
            "live_execution_enabled", False
        )

        invalid_upload = (
            any(
                isinstance(wdata.get(slot), dict)
                and wdata.get(slot).get("valid") is False
                for slot in (
                    "old_spec_upload",
                    "new_spec_upload",
                )
            )
            or wdata.get(
                "invalid_supporting_uploads",
                False,
            )
        )

        if not live_available:
            st.warning(
                f"Live mode unavailable: "
                f"{readiness.get('status_label', 'Check configuration.')}"
            )
        if invalid_upload:
            st.error(
                "One or more uploaded documents failed validation. "
                "Please replace or remove invalid files before running a live assessment."
            )

        st.caption(
            "Live mode transmits assessment data and "
            "extracted document text to Google Gemini. "
            "Only use synthetic or authorized documents. "
            "Execution may take several minutes."
        )
        confirmed = st.checkbox(
            "I authorize sending assessment data to Gemini "
            "and consuming API quota. "
            "Human QA review remains mandatory.",
            key="wiz_live_confirm",
            disabled=not live_available or invalid_upload,
        )

        if st.button(
            "Run Live AI Assessment",
            key="wiz_run_live_btn",
            type="secondary",
            icon=":material/bolt:",
            disabled=(
                is_running
                or not live_available
                or not confirmed
                or invalid_upload
            ),
            use_container_width=True,
        ):
            st.session_state[
                "is_submitting_assessment"
            ] = True
            try:
                payload = _build_case_payload(wdata)

                # Remove previous results to prevent stale
                # findings from appearing during a new run.
                st.session_state["active_assessment"] = payload
                st.session_state["assessment_result"] = None
                st.session_state["qa_review"] = {
                    "decision": "Review pending",
                    "reviewer_name": "",
                    "comments": "",
                    "timestamp": "",
                }

                with st.spinner(
                    "Running live multi-agent verification. "
                    "Analyzing evidence, production risks, "
                    "label discrepancies and possible rechecks..."
                ):
                    result = run_assessment(
                        payload,
                        mode="LIVE",
                    )

                st.session_state[
                    "assessment_result"
                ] = result
            except Exception as exc:
                st.session_state["assessment_result"] = {
                    "mode": "LIVE",
                    "workflow_status": "FAILED",
                    "error": (
                        f"Live assessment failed: "
                        f"{type(exc).__name__}"
                    ),
                    "final_report": None,
                    "review_status": "HUMAN_REVIEW_REQUIRED",
                    "production_release_authorized": False,
                }
            finally:
                st.session_state[
                    "is_submitting_assessment"
                ] = False
            st.rerun()

    latest_result = st.session_state.get(
        "assessment_result"
    )
    if latest_result and latest_result.get("mode") == "LIVE":
        if latest_result.get("workflow_status") == "COMPLETED":
            st.success(
                "Live AI assessment completed. "
                "Mandatory human QA review is required."
            )
            report = latest_result.get("final_report") or {}
            m1, m2, m3 = st.columns(3)
            m1.metric(
                "Evidence Sources",
                report.get("registered_source_count", 0),
            )
            m2.metric(
                "Recheck Cycles",
                report.get("recheck_count", 0),
            )
            m3.metric(
                "Label Discrepancies",
                len(report.get("label_discrepancies") or []),
            )
            st.write(
                "**Evidence validation:**",
                report.get(
                    "evidence_validation_status",
                    "UNKNOWN",
                ),
            )
            st.warning(
                "AI findings do not authorize production release."
            )
        else:
            st.error(
                "Live assessment failed or verification "
                "could not be completed."
            )
            st.caption(
                latest_result.get(
                    "error",
                    "Inspect the workflow execution details "
                    "for further information."
                )
            )
            st.info(
                "No simulated results have been substituted "
                "for this failed live assessment."
            )

    if st.session_state.get("assessment_result"):
        st.markdown("---")
        c_nav1, c_nav2, _ = st.columns([1.6, 1.6, 2.8])
        with c_nav1:
            if st.button("Inspect AI Agent Analysis", key="wiz_goto_agents", use_container_width=True):
                st.session_state["current_page"] = "AI Agent Analysis"
                st.rerun()
        with c_nav2:
            if st.button("Inspect Risk & Labels", key="wiz_goto_risk", use_container_width=True):
                st.session_state["current_page"] = "Risk Assessment"
                st.rerun()

    st.markdown("---")
    if st.button("Back", key="wiz_s5_back"):
        st.session_state["wizard_step"] = 4
        st.rerun()


def render_new_assessment() -> None:
    """Render the multi-step New Assessment Wizard."""
    _init_wizard_state()
    st.title("New Allergen Verification Assessment")
    render_simulated_banner()

    step = st.session_state["wizard_step"]
    _render_stepper(step)

    wdata = st.session_state["wizard_data"]
    ref = load_reference_data()

    if step == 1:
        _render_step1(wdata)
    elif step == 2:
        _render_step2(wdata, ref)
    elif step == 3:
        _render_step3(wdata)
    elif step == 4:
        _render_step4(wdata)
    else:
        _render_step5(wdata)
