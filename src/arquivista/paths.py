"""Resource path helpers compatible with development and PyInstaller bundles."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller frozen bundle."""
    return bool(getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None))


def get_base_dir() -> Path:
    """Return the application base directory (PyInstaller _MEIPASS or repo root)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parents[2]


def get_resource_path(*parts: str | Path) -> Path:
    """Resolve a resource path relative to the application base directory."""
    return get_base_dir().joinpath(*parts)


def get_mascote_path() -> Path:
    """Return the path to the Archie mascot PNG asset."""
    return get_resource_path("assets", "mascote.png")


def get_icon_path() -> Path:
    """Return the path to the Archie Windows ICO asset."""
    return get_resource_path("assets", "mascote.ico")


def get_customtkinter_assets_dir() -> Path:
    """Return CustomTkinter's assets directory without importing tkinter."""
    if is_frozen():
        return get_base_dir() / "customtkinter" / "assets"

    spec = importlib.util.find_spec("customtkinter")
    if spec is None or not spec.submodule_search_locations:
        raise FileNotFoundError("Pacote 'customtkinter' não encontrado no ambiente Python.")
    return Path(spec.submodule_search_locations[0]) / "assets"
