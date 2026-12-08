"""Recursive PDF discovery and cached library processing pipeline."""

from __future__ import annotations

from pathlib import Path


def discover_pdfs(root_folder: Path | str) -> list[tuple[Path, str]]:
    """Recursively find all PDF files under root_folder sorted by POSIX relative path."""
    root = Path(root_folder).resolve()
    discovered: list[tuple[Path, str]] = []
    for entry in root.rglob("*"):
        if entry.is_file() and entry.suffix.lower() == ".pdf":
            rel_posix = entry.relative_to(root).as_posix()
            discovered.append((entry, rel_posix))
    discovered.sort(key=lambda item: item[1].lower())
    return discovered
