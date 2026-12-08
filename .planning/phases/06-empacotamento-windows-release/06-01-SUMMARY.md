# Summary — Plano 06-01 (Centralização `_MEIPASS`, Ícone ICO e `Arquivista.spec`)

- **Fase:** `06-empacotamento-windows-release`
- **Plano:** `06-01-PLAN.md` (Wave 1)
- **Status:** Concluído
- **Commit:** `b75e965` — `feat(packaging): centralize _MEIPASS resources, add mascot ICO and Arquivista.spec`

## O Que Foi Executado
1. **TDD RED (`tests/test_packaging.py`):**
   - Criados 4 testes cobrindo helpers `_MEIPASS` em dev e frozen (`is_frozen`, `get_mascote_path`, `get_icon_path`, `get_customtkinter_assets_dir` sem importar `tkinter`), validação do ICO via Pillow, integridade AST de `scripts/run_arquivista.py` e `Arquivista.spec` (`collect_data_files("customtkinter")`, `upx=False`, sem `"unittest"` em `excludes`, sem caminhos absolutos) e uso centralizado em `theme.py`/`app.py`.
   - Confirmado estado RED (`4 failed` especificamente por `cannot import name` em `arquivista.paths`).
2. **TDD GREEN & REFACTOR:**
   - [assets/mascote.ico](file:///home/mads/Agente_Arquivista_teste/assets/mascote.ico): gerado em multi-resolução (`16x16` até `256x256`) a partir de `assets/mascote.png`.
   - [src/arquivista/paths.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/paths.py): adicionados `is_frozen()`, `get_mascote_path()`, `get_icon_path()` e `get_customtkinter_assets_dir()` (mantendo `get_base_dir()` compatível com `tests/test_foundation.py`).
   - [src/arquivista/ui/theme.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/ui/theme.py) e [src/arquivista/ui/app.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/ui/app.py): integrados com `get_mascote_path()` e `get_icon_path()` + `iconbitmap()` sob `win32`.
   - [scripts/run_arquivista.py](file:///home/mads/Agente_Arquivista_teste/scripts/run_arquivista.py) e [Arquivista.spec](file:///home/mads/Agente_Arquivista_teste/Arquivista.spec): entrypoint limpo e spec PyInstaller 6+ reproduzível.
   - Executado `MPLCONFIGDIR=/tmp/mpl-cache .venv/bin/pytest -v -W error` → **93 passed, 1 skipped in 4.88s** (0 warnings).
