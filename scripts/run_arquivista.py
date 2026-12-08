"""Top-level launcher script for development and PyInstaller packaging."""

from __future__ import annotations

from pathlib import Path
import sys

if not getattr(sys, "frozen", False):
    _src_dir = Path(__file__).resolve().parents[1] / "src"
    if str(_src_dir) not in sys.path:
        sys.path.insert(0, str(_src_dir))

from arquivista.ui.app import main

if __name__ == "__main__":
    main()
