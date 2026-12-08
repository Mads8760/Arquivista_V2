"""TDD suite for PyInstaller resource resolution, mascot ICO, spec, CI, and v2.0 docs."""

from __future__ import annotations

import ast
from pathlib import Path
import sys

from PIL import Image

from arquivista.paths import get_base_dir


def test_paths_helpers_resolve_mascote_icon_and_ctk_assets_in_dev(monkeypatch) -> None:
    from arquivista.paths import (
        get_customtkinter_assets_dir,
        get_icon_path,
        get_mascote_path,
        is_frozen,
    )

    assert is_frozen() is False

    mascote = get_mascote_path()
    assert mascote.is_file()
    assert mascote.name == "mascote.png"

    icon = get_icon_path()
    assert icon.is_file()
    assert icon.name == "mascote.ico"
    with Image.open(icon) as ico_img:
        assert ico_img.format == "ICO"

    # Block tkinter import explicitly so this test is OS- and collection-order-independent
    monkeypatch.setitem(sys.modules, "tkinter", None)
    ctk_assets = get_customtkinter_assets_dir()
    assert ctk_assets.is_dir()
    assert (ctk_assets / "themes" / "blue.json").is_file()


def test_paths_helpers_resolve_under_meipass_when_frozen(monkeypatch, tmp_path: Path) -> None:
    from arquivista.paths import (
        get_customtkinter_assets_dir,
        get_icon_path,
        get_mascote_path,
        is_frozen,
    )

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    assert is_frozen() is True
    assert get_mascote_path() == tmp_path / "assets" / "mascote.png"
    assert get_icon_path() == tmp_path / "assets" / "mascote.ico"
    assert get_customtkinter_assets_dir() == tmp_path / "customtkinter" / "assets"


def test_launcher_and_pyinstaller_spec_have_valid_ast_and_required_entries() -> None:
    base = get_base_dir()
    launcher_path = base / "scripts" / "run_arquivista.py"
    spec_path = base / "Arquivista.spec"

    assert launcher_path.is_file()
    assert spec_path.is_file()

    launcher_src = launcher_path.read_text(encoding="utf-8")
    spec_src = spec_path.read_text(encoding="utf-8")

    ast.parse(launcher_src, filename=str(launcher_path))
    spec_tree = ast.parse(spec_src, filename=str(spec_path))

    # No machine-specific absolute paths in spec
    assert "C:\\Users" not in spec_src
    assert "/home/" not in spec_src

    # Verify collect_data_files("customtkinter")
    collect_calls = [
        node
        for node in ast.walk(spec_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "collect_data_files"
    ]
    assert len(collect_calls) >= 1
    assert any(
        isinstance(arg, ast.Constant) and arg.value == "customtkinter"
        for call in collect_calls
        for arg in call.args
    )

    # Verify Analysis() arguments
    analysis_calls = [
        node
        for node in ast.walk(spec_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "Analysis"
    ]
    assert len(analysis_calls) == 1
    analysis_call = analysis_calls[0]
    assert "scripts/run_arquivista.py" in ast.unparse(analysis_call.args[0])
    analysis_kw = {kw.arg: ast.unparse(kw.value) for kw in analysis_call.keywords if kw.arg}
    assert "'src'" in analysis_kw.get("pathex", "")
    assert "PIL._tkinter_finder" in analysis_kw.get("hiddenimports", "")
    assert "matplotlib.backends.backend_tkagg" in analysis_kw.get("hiddenimports", "")
    assert "pytest" in analysis_kw.get("excludes", "")
    assert "unittest" not in analysis_kw.get("excludes", "")

    assert "assets/mascote.png" in spec_src
    assert "assets/mascote.ico" in spec_src

    # Verify EXE() arguments
    exe_calls = [
        node
        for node in ast.walk(spec_tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "EXE"
    ]
    assert len(exe_calls) == 1
    exe_kw = {kw.arg: ast.unparse(kw.value) for kw in exe_calls[0].keywords if kw.arg}
    assert exe_kw.get("name") == "'Arquivista'"
    assert exe_kw.get("console") == "False"
    assert exe_kw.get("upx") == "False"
    assert "assets/mascote.ico" in exe_kw.get("icon", "")


def test_theme_and_app_use_centralized_path_helpers() -> None:
    base = get_base_dir()
    theme_src = (base / "src" / "arquivista" / "ui" / "theme.py").read_text(encoding="utf-8")
    app_src = (base / "src" / "arquivista" / "ui" / "app.py").read_text(encoding="utf-8")

    theme_tree = ast.parse(theme_src)
    app_tree = ast.parse(app_src)

    theme_calls = {
        node.func.id
        for node in ast.walk(theme_tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "get_mascote_path" in theme_calls

    app_name_calls = {
        node.func.id
        for node in ast.walk(app_tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    app_attr_calls = {
        node.func.attr
        for node in ast.walk(app_tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "get_icon_path" in app_name_calls
    assert "iconbitmap" in app_attr_calls
    assert "win32" in app_src


def test_windows_build_script_exists_and_invokes_pytest_and_spec() -> None:
    base = get_base_dir()
    script_path = base / "scripts" / "build_windows.ps1"
    assert script_path.is_file()

    content = script_path.read_text(encoding="utf-8")
    # Pure ASCII avoids mojibake in Windows PowerShell 5.1
    assert content.isascii()
    assert '$ErrorActionPreference = "Stop"' in content
    assert "$PSScriptRoot" in content
    assert "$LASTEXITCODE" in content
    assert "requirements-dev.txt" in content
    assert "pyinstaller" in content.lower()
    assert "pytest" in content
    assert "pyinstaller --clean --noconfirm Arquivista.spec" in content
    assert "dist\\Arquivista.exe" in content


def test_github_actions_windows_workflow_is_well_formed() -> None:
    base = get_base_dir()
    wf_path = base / ".github" / "workflows" / "build-windows.yml"
    assert wf_path.is_file()

    content = wf_path.read_text(encoding="utf-8")
    assert "\t" not in content
    assert "workflow_dispatch:" in content
    assert "runs-on: windows-latest" in content
    assert "shell: pwsh" in content
    assert 'python-version: "3.12"' in content
    assert "pytest -v -W error" in content
    assert "pyinstaller --clean --noconfirm Arquivista.spec" in content
    assert "actions/upload-artifact@v4" in content
    assert "Arquivista.exe" in content
    assert "Leia_me_Instruções.txt" in content


def test_user_instructions_and_readme_document_v2_features() -> None:
    base = get_base_dir()
    leia_me = (base / "Leia_me_Instruções.txt").read_text(encoding="utf-8")
    readme_path = base / "README.md"
    assert readme_path.is_file()
    readme = readme_path.read_text(encoding="utf-8")

    # Leia_me_Instruções.txt preserves authorship/feedback and documents v2.0 features
    for required in (
        "2.0",
        "Madelu Lopes",
        "madelu.lopes@uece.br",
        "Archie",
        "subpastas",
        "cache",
        "Reprocessar",
        "acento",
        "2020-2024",
        "Detalhes",
        "Resumo",
        "Insights do Archie",
        "CSV",
    ):
        assert required.lower() in leia_me.lower(), f"Missing '{required}' in Leia_me_Instruções.txt"

    # README.md documents architecture, dev/test workflow, and Windows build options
    for required in (
        "2.0",
        "src/arquivista",
        "python -m arquivista",
        "pytest",
        "scripts/build_windows.ps1",
        "GitHub Actions",
        "Arquivista.exe",
    ):
        assert required in readme, f"Missing '{required}' in README.md"
