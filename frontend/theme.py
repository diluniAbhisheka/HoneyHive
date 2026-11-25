"""Design tokens, typography, CSS injection, and safe HTML rendering for AllerGuard AI."""

from pathlib import Path
import re
import textwrap
import streamlit as st

APP_NAME = "AllerGuard AI"
APP_TAGLINE = "Intelligent Allergen Verification for Food Manufacturing"
TEAM_NAME = "Pocket Rockets"
EVENT_NAME = "Innodata AI Catalyst ’26"

PALETTE = {
    "bg_main": "#0B1120",
    "bg_secondary": "#0F172A",
    "bg_card": "#131E30",
    "bg_elevated": "#1E293B",
    "border": "#253349",
    "accent_primary": "#2DD4BF",
    "accent_secondary": "#38BDF8",
    "success": "#34D399",
    "warning": "#FBBF24",
    "critical": "#F87171",
    "text_primary": "#F1F5F9",
    "text_secondary": "#CBD5E1",
    "text_muted": "#94A3B8",
}


def normalize_html(markup: str) -> str:
    """Dedent and strip per-line leading indentation so Markdown never treats HTML as code."""
    dedented = textwrap.dedent(markup).strip()
    return "\n".join(line.lstrip() for line in dedented.splitlines())


def render_html(markup: str) -> None:
    """Render trusted application-generated HTML safely without Markdown code-block parsing."""
    cleaned = normalize_html(markup)
    if not cleaned:
        return
    if hasattr(st, "html"):
        st.html(cleaned)
    else:
        st.markdown(cleaned, unsafe_allow_html=True)


def inject_theme() -> None:
    """Inject the custom CSS design system into the Streamlit page."""
    css_path = Path(__file__).parent / "assets" / "styles.css"
    css = css_path.read_text(encoding="utf-8")
    # Remove any accidental blank lines inside CSS blocks and inject via st.html/markdown
    css_compact = re.sub(r"\n\s*\n", "\n", css).strip()
    if hasattr(st, "html"):
        st.html(f"<style>{css_compact}</style>")
    else:
        st.markdown(f"<style>{css_compact}</style>", unsafe_allow_html=True)
