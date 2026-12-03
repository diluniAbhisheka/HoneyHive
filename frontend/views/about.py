"""About the System page for HoneyHive."""

from __future__ import annotations

import html
import streamlit as st

from frontend.components.status_indicators import render_safety_notice
from frontend.theme import (
    APP_DOMAIN,
    APP_NAME,
    APP_SUBTITLE,
    APP_TAGLINE,
    honeyhive_logo_svg,
    render_html,
)

_CAPABILITIES = [
    (
        "Ingredient Intelligence",
        "Extracts confirmed and precautionary allergens from supplier specifications, recipes, and proposed substitutions.",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--ag-accent-text)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6"/><path d="M10 3v6l-4.5 7.5A2 2 0 0 0 7.2 19.5h9.6a2 2 0 0 0 1.7-3L14 9V3"/></svg>',
    ),
    (
        "Production Risk",
        "Evaluates shared production lines, potential cross-contact exposure pathways, and cleaning verification adequacy.",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--ag-accent-text)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    ),
    (
        "Independent Verification",
        "Audits upstream findings against original source records, checks draft labels for discrepancies, and requests targeted rechecks.",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--ag-accent-text)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>',
    ),
    (
        "Human QA Review",
        "Presents traceable evidence and unresolved gaps in a structured sign-off workspace with exportable audit records.",
        '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--ag-accent-text)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><polyline points="16 11 18 13 22 9"/></svg>',
    ),
]

_WORKFLOW_STAGES = [
    ("01", "Evidence Collection"),
    ("02", "Ingredient Analysis"),
    ("03", "Production Risk Assessment"),
    ("04", "Independent Verification"),
    ("05", "Human QA Review"),
]


def render_about() -> None:
    """Render the executive product overview for HoneyHive."""
    # 1. Product introduction
    render_html(
        f"""
        <div class="ag-card-hero">
            <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0.75rem; margin-bottom:0.65rem;">
                <div style="display:flex; align-items:center; gap:0.75rem;">
                    {honeyhive_logo_svg(44)}
                    <div>
                        <div style="font-size:1.5rem; font-weight:700; color:var(--ag-text); letter-spacing:-0.015em; line-height:1.15;">
                            {html.escape(APP_NAME)}
                        </div>
                        <div style="font-size:0.92rem; font-weight:600; color:var(--ag-accent-text); margin-top:0.15rem;">
                            {html.escape(APP_SUBTITLE)}
                        </div>
                    </div>
                </div>
                <span class="ag-badge ag-badge-teal">Research Prototype</span>
            </div>
            <div style="font-size:0.9rem; font-weight:600; color:var(--ag-text); margin-bottom:0.45rem;">
                {html.escape(APP_TAGLINE)}
            </div>
            <div style="font-size:0.89rem; line-height:1.6; color:var(--ag-text-sec); max-width:78ch;">
                HoneyHive coordinates three specialized AI agents to help food manufacturing quality assurance
                teams verify allergen profiles, shared-line cross-contact exposure, and draft product labels
                whenever ingredients, suppliers, or recipes change.
            </div>
        </div>
        """
    )

    # 2. Core capabilities (2x2 grid)
    st.markdown("### Core Capabilities")
    row1 = st.columns(2, gap="medium")
    row2 = st.columns(2, gap="medium")
    slots = [row1[0], row1[1], row2[0], row2[1]]

    for col, (title, desc, icon_svg) in zip(slots, _CAPABILITIES):
        with col:
            render_html(
                f"""
                <div class="ag-card" style="padding:1.15rem 1.25rem; min-height:126px; display:flex; flex-direction:column; justify-content:flex-start; gap:0.5rem;">
                    <div style="display:flex; align-items:center; gap:0.6rem;">
                        <div style="width:36px; height:36px; border-radius:8px; background:var(--ag-honey-tint); border:1px solid var(--ag-honey-border); display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                            {icon_svg}
                        </div>
                        <div style="font-size:0.96rem; font-weight:600; color:var(--ag-text);">
                            {html.escape(title)}
                        </div>
                    </div>
                    <div style="font-size:0.85rem; line-height:1.55; color:var(--ag-text-sec);">
                        {html.escape(desc)}
                    </div>
                </div>
                """
            )

    # 3. How it works (5-stage workflow)
    st.markdown("### How It Works")
    stage_blocks = []
    for idx, (num, label) in enumerate(_WORKFLOW_STAGES):
        stage_blocks.append(
            f"""
            <div style="flex:1 1 150px; background:var(--ag-bg-card); border:1px solid var(--ag-border); border-top:3px solid var(--ag-accent); border-radius:10px; padding:0.85rem 0.95rem; box-shadow:var(--ag-shadow);">
                <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.08em; color:var(--ag-accent-text); margin-bottom:0.25rem;">
                    STEP {num}
                </div>
                <div style="font-size:0.86rem; font-weight:600; color:var(--ag-text); line-height:1.3;">
                    {html.escape(label)}
                </div>
            </div>
            """
        )
        if idx < len(_WORKFLOW_STAGES) - 1:
            stage_blocks.append(
                '<div style="display:flex; align-items:center; justify-content:center; color:var(--ag-text-sec); font-size:1rem; font-weight:600; padding:0 0.1rem;" aria-hidden="true">&rarr;</div>'
            )

    render_html(
        f"""
        <div style="display:flex; flex-wrap:wrap; align-items:stretch; gap:0.5rem; margin:0.4rem 0 1.25rem 0;">
            {"".join(stage_blocks)}
        </div>
        """
    )

    # 4. Responsible AI
    st.markdown("### Responsible AI")
    render_safety_notice()
    render_html(
        """
        <div class="ag-card" style="padding:1rem 1.25rem; margin-bottom:1.25rem;">
            <div style="font-size:0.86rem; line-height:1.6; color:var(--ag-text-sec);">
                This research prototype operates on synthetic manufacturing records and is designed strictly as a
                decision-support tool. It does not independently certify food safety, replace accredited allergen
                testing, or authorize production release.
            </div>
        </div>
        """
    )

    # 5. Credits
    render_html(
        f"""
        <div style="border-top:1px solid var(--ag-border); padding-top:1rem; margin-top:0.5rem; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
            <div style="font-size:0.84rem; font-weight:600; color:var(--ag-text);">
                Originally developed by SLIIT contributors
            </div>
            <div style="font-size:0.82rem; color:var(--ag-text-sec);">
                {html.escape(APP_NAME)} &nbsp;|&nbsp; {html.escape(APP_DOMAIN)}
            </div>
        </div>
        """
    )
