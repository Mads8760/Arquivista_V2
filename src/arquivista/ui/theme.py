"""Accessible Archie color palette (WCAG AA) and safe mascot image loader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from arquivista.paths import get_resource_path


@dataclass(frozen=True, slots=True)
class ArchieTheme:
    """Warm parchment/library color palette verified for WCAG AA contrast."""

    bg_app: str = "#F6F1EA"
    bg_surface: str = "#FFFFFF"
    bg_header: str = "#4E3829"
    bg_subtle: str = "#EDE4D8"
    text_primary: str = "#231A14"
    text_muted: str = "#5A4638"
    text_on_dark: str = "#FAF6F0"
    accent: str = "#7C4D2B"
    accent_hover: str = "#5F391E"
    danger: str = "#9E2A2B"
    border: str = "#D6C7B2"
    chart_bar_authors: str = "#7C4D2B"
    chart_bar_years: str = "#3B6978"
    chart_bar_keywords: str = "#4F6D4A"


ARCHIE_THEME = ArchieTheme()


def _relative_luminance(hex_color: str) -> float:
    cleaned = hex_color.lstrip("#")
    r, g, b = (int(cleaned[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def _linearize(channel: float) -> float:
        return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

    return 0.2126 * _linearize(r) + 0.7152 * _linearize(g) + 0.0722 * _linearize(b)


def contrast_ratio(hex_fg: str, hex_bg: str) -> float:
    """Calculate the WCAG 2.1 contrast ratio between two hex colors."""
    l1 = _relative_luminance(hex_fg)
    l2 = _relative_luminance(hex_bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def load_mascote_image(
    size: tuple[int, int] = (60, 60),
    *,
    resource_path: Path | None = None,
) -> Image.Image | None:
    """Load and resize the Archie mascot PNG; return None gracefully if missing/invalid."""
    path = resource_path if resource_path is not None else get_resource_path("assets", "mascote.png")
    if not path.is_file():
        return None
    try:
        with Image.open(path) as img:
            resized = img.resize(size, Image.Resampling.LANCZOS)
            return resized.copy()
    except Exception:
        return None
