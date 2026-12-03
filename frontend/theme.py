"""Design tokens, typography, HoneyHive logo, CSS injection, and safe HTML rendering."""

from pathlib import Path
import re
import textwrap
import streamlit as st

APP_NAME = "HoneyHive"
APP_SUBTITLE = "Intelligent Food Quality Assurance"
APP_TAGLINE = "Every ingredient matters. Every finding verified."
APP_DOMAIN = "Food Manufacturing"

LIGHT_PALETTE = {
    "bg_main": "#FFFBF5",
    "bg_sidebar": "#F5E8CF",
    "bg_secondary": "#FDF4E3",
    "bg_card": "#FFFFFF",
    "bg_elevated": "#FBF2DF",
    "border": "#E7D4A5",
    "accent_primary": "#F59E0B",
    "accent_secondary": "#D97706",
    "accent_text": "#92400E",
    "honeycomb_accent": "#FDE68A",
    "btn_primary_bg": "#F59E0B",
    "btn_primary_hover": "#D97706",
    "btn_primary_text": "#422006",
    "info": "#0369A1",
    "info_bg": "#E0F2FE",
    "info_border": "#7DD3FC",
    "success": "#15803D",
    "success_bg": "#DCFCE7",
    "success_border": "#86EFAC",
    "warning": "#92400E",
    "warning_bg": "#FEF3C7",
    "warning_border": "#F59E0B",
    "critical": "#B91C1C",
    "critical_bg": "#FEE2E2",
    "critical_border": "#FCA5A5",
    "text_primary": "#442A17",
    "text_secondary": "#78716C",
    "text_muted": "#78716C",
    "honey_tint": "rgba(245, 158, 11, 0.14)",
    "honey_tint_hover": "rgba(245, 158, 11, 0.22)",
    "honey_border": "rgba(217, 119, 6, 0.42)",
    "pattern_stroke": "rgba(217, 119, 6, 0.08)",
    "shadow": "0 1px 3px rgba(68, 42, 23, 0.06)",
}

DARK_PALETTE = {
    "bg_main": "#1C1917",
    "bg_sidebar": "#211C17",
    "bg_secondary": "#24201D",
    "bg_card": "#292524",
    "bg_elevated": "#36302A",
    "border": "#57534E",
    "accent_primary": "#FBBF24",
    "accent_secondary": "#F59E0B",
    "accent_text": "#FBBF24",
    "honeycomb_accent": "#4A3A1E",
    "btn_primary_bg": "#FBBF24",
    "btn_primary_hover": "#F59E0B",
    "btn_primary_text": "#422006",
    "info": "#38BDF8",
    "info_bg": "rgba(56, 189, 248, 0.14)",
    "info_border": "rgba(56, 189, 248, 0.40)",
    "success": "#34D399",
    "success_bg": "rgba(52, 211, 153, 0.14)",
    "success_border": "rgba(52, 211, 153, 0.38)",
    "warning": "#FBBF24",
    "warning_bg": "rgba(251, 191, 36, 0.14)",
    "warning_border": "rgba(251, 191, 36, 0.42)",
    "critical": "#F87171",
    "critical_bg": "rgba(248, 113, 113, 0.16)",
    "critical_border": "rgba(248, 113, 113, 0.45)",
    "text_primary": "#FAF5E9",
    "text_secondary": "#D6D3D1",
    "text_muted": "#A8A29E",
    "honey_tint": "rgba(251, 191, 36, 0.14)",
    "honey_tint_hover": "rgba(251, 191, 36, 0.22)",
    "honey_border": "rgba(251, 191, 36, 0.40)",
    "pattern_stroke": "rgba(251, 191, 36, 0.07)",
    "shadow": "0 2px 6px rgba(0, 0, 0, 0.28)",
}

# Retained alias for backwards compatibility with any callers importing PALETTE
PALETTE = DARK_PALETTE


def is_light_theme() -> bool:
    """Follow the native Streamlit browser theme; default to light if unavailable."""
    theme = getattr(st.context, "theme", None)
    return str(getattr(theme, "type", "light")).lower() != "dark"


def get_palette() -> dict[str, str]:
    """Return the active HoneyHive color palette for the current Streamlit theme."""
    return LIGHT_PALETTE if is_light_theme() else DARK_PALETTE


def theme_color(color: str) -> str:
    """Resolve a semantic palette key or pass through a raw color."""
    return get_palette().get(color, color)


def honeyhive_logo_svg(size: int = 34) -> str:
    """Return a minimal geometric HoneyHive logo of three connected honeycomb hexagons."""
    light = is_light_theme()
    hex_top = "#F59E0B" if light else "#FBBF24"
    hex_left = "#FDE68A" if light else "#D97706"
    hex_right = "#D97706" if light else "#F59E0B"
    stroke = "#442A17" if light else "#1C1917"
    core_dot = "#FFFBF5" if light else "#FAF5E9"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true" style="flex-shrink:0;">'
        # Top hexagon (Agent 1: Ingredient & Recipe)
        f'<polygon points="20,3 27.36,7.25 27.36,15.75 20,20 12.64,15.75 12.64,7.25" '
        f'fill="{hex_top}" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>'
        # Bottom-left hexagon (Agent 2: Production Risk)
        f'<polygon points="12.64,15.75 20,20 20,28.5 12.64,32.75 5.28,28.5 5.28,20" '
        f'fill="{hex_left}" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>'
        # Bottom-right hexagon (Agent 3: Compliance Verifier)
        f'<polygon points="27.36,15.75 34.72,20 34.72,28.5 27.36,32.75 20,28.5 20,20" '
        f'fill="{hex_right}" stroke="{stroke}" stroke-width="1.6" stroke-linejoin="round"/>'
        # Central verification nexus
        f'<circle cx="20" cy="20" r="2.2" fill="{core_dot}" stroke="{stroke}" stroke-width="1.2"/>'
        "</svg>"
    )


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


def _build_theme_variables_css() -> str:
    p = get_palette()
    return f"""
    :root {{
        --ag-text: {p['text_primary']};
        --ag-text-sec: {p['text_secondary']};
        --ag-text-muted: {p['text_muted']};
        --ag-bg-main: {p['bg_main']};
        --ag-bg-sidebar: {p['bg_sidebar']};
        --ag-bg-secondary: {p['bg_secondary']};
        --ag-bg-card: {p['bg_card']};
        --ag-bg-elevated: {p['bg_elevated']};
        --ag-border: {p['border']};
        --ag-accent: {p['accent_primary']};
        --ag-accent-hover: {p['accent_secondary']};
        --ag-accent-text: {p['accent_text']};
        --ag-accent-sec: {p['info']};
        --ag-honeycomb: {p['honeycomb_accent']};
        --ag-btn-primary-bg: {p['btn_primary_bg']};
        --ag-btn-primary-hover: {p['btn_primary_hover']};
        --ag-btn-primary-text: {p['btn_primary_text']};
        --ag-info: {p['info']};
        --ag-info-bg: {p['info_bg']};
        --ag-info-border: {p['info_border']};
        --ag-success: {p['success']};
        --ag-success-bg: {p['success_bg']};
        --ag-success-border: {p['success_border']};
        --ag-warning: {p['warning']};
        --ag-warning-bg: {p['warning_bg']};
        --ag-warning-border: {p['warning_border']};
        --ag-critical: {p['critical']};
        --ag-critical-bg: {p['critical_bg']};
        --ag-critical-border: {p['critical_border']};
        --ag-honey-tint: {p['honey_tint']};
        --ag-honey-tint-hover: {p['honey_tint_hover']};
        --ag-honey-border: {p['honey_border']};
        --ag-pattern-stroke: {p['pattern_stroke']};
        --ag-shadow: {p['shadow']};
    }}
    """


def inject_theme() -> None:
    """Inject the HoneyHive CSS design system into the Streamlit page."""
    css_path = Path(__file__).parent / "assets" / "styles.css"
    css = _build_theme_variables_css() + "\n" + css_path.read_text(encoding="utf-8")
    css_compact = re.sub(r"\n\s*\n", "\n", css).strip()
    if hasattr(st, "html"):
        st.html(f"<style>{css_compact}</style>")
    else:
        st.markdown(f"<style>{css_compact}</style>", unsafe_allow_html=True)


def theme_dot(dot: str) -> str:
    return dot
