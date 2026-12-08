# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for Agente Arquivista v2.0 (Windows standalone EXE)."""

from PyInstaller.utils.hooks import collect_data_files

customtkinter_datas = collect_data_files("customtkinter")

app_datas = [
    ("assets/mascote.png", "assets"),
    ("assets/mascote.ico", "assets"),
] + customtkinter_datas

a = Analysis(
    ["scripts/run_arquivista.py"],
    pathex=["src"],
    binaries=[],
    datas=app_datas,
    hiddenimports=[
        "PIL._tkinter_finder",
        "matplotlib.backends.backend_tkagg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "pytest",
        "_pytest",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Arquivista",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/mascote.ico",
)
