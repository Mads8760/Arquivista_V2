"""Resource path helpers compatible with development and PyInstaller bundles."""

from __future__ import annotations

import sys
from pathlib import Path


def get_base_dir() -> Path:
    """Return the application base directory (PyInstaller _MEIPASS or repo root)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parents[2]


def get_resource_path(*parts: str | Path) -> Path:
    """Resolve a resource path relative to the application base directory."""
    return get_base_dir().joinpath(*parts)
