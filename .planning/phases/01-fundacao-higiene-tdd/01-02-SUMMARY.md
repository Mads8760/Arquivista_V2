# Summary — Plano 01-02 (Estrutura Modular, Ambiente `.venv` e Fundação TDD)

- **Fase:** `01-fundacao-higiene-tdd`
- **Plano:** `01-02-PLAN.md` (Wave 2)
- **Status:** Concluído
- **Commit:** `39b33a3` — `feat(foundation): scaffold src layout, venv dependencies, and TDD test suite`

## O Que Foi Executado
1. **Dependências e `.venv` (`REPO-03`):**
   - Criados `pyproject.toml` (`src`-layout com `pythonpath = ["src"]`), `requirements.txt` e `requirements-dev.txt`
   - Nota de ajuste em `requirements.txt`: fixado `PyMuPDF>=1.24.0,<2.0` (`1.28.2` instalado) porque `PyMuPDF 2.2` puxava `onnxruntime` + `networkx` (bloat desnecessário para o executável offline)
   - Ambiente virtual `.venv` criado em Python 3.12.3 com `PyMuPDF 1.28.2`, `pandas 3.1.2`, `Pillow 13.0.0`, `matplotlib 3.11.2`, `seaborn 0.13.2`, `customtkinter 6.0.0` e `pytest 9.2.0`
2. **TDD RED (`REPO-04`):**
   - Criado `tests/conftest.py` com fixture `make_academic_pdf` usando `import pymupdf` + `page.insert_htmlbox` + `html.escape` (preservando 100% Unicode incluindo acentos, `•` e `–`, além de tamanhos de fonte distintos)
   - Criado `tests/test_foundation.py` (5 testes)
   - Executado `.venv/bin/pytest tests/test_foundation.py` antes de criar `src/arquivista/` → confirmado **RED** (`4 failed, 1 passed` especificamente por `ModuleNotFoundError: No module named 'arquivista'`)
3. **TDD GREEN & REFACTOR (`REPO-02`):**
   - Criados `src/arquivista/__init__.py` (`__version__ = "2.0.0"`) e `src/arquivista/paths.py` (`get_base_dir`, `get_resource_path` com suporte a `sys._MEIPASS`)
   - Executado `.venv/bin/pytest -v -W error::DeprecationWarning` → **5 passed in 0.38s** sem warnings

## Pendência Registrada para Fase 5
- `python3-tk` (`tkinter`) não está instalado no host Linux atual (`sudo apt install python3-tk` será necessário antes de executar a interface CustomTkinter na Fase 5; não impacta Fases 1–4 headless).
