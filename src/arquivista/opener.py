"""Non-blocking cross-platform PDF opener service."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


def open_pdf(file_path: Path | str) -> None:
    """Open a PDF in the default system viewer without blocking the UI thread."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {path}")

    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
