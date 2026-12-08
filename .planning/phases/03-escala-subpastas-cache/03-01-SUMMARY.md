# Summary — Plano 03-01 (Descoberta Recursiva e Cache Local SQLite)

- **Fase:** `03-escala-subpastas-cache`
- **Plano:** `03-01-PLAN.md` (Wave 1)
- **Status:** Concluído
- **Commit:** `5fe327c` — `feat(cache): add recursive PDF discovery and SQLite ArticleCache`

## O Que Foi Executado
1. **Extensão da Fixture e TDD RED:**
   - [tests/conftest.py](file:///home/mads/Agente_Arquivista_teste/tests/conftest.py): adicionado parâmetro opcional `subdir` em `make_academic_pdf` (zero regressão: 48/48 testes anteriores passando).
   - [tests/test_cache.py](file:///home/mads/Agente_Arquivista_teste/tests/test_cache.py): 6 testes unitários criados e estado RED confirmado antes da implementação.
2. **TDD GREEN & REFACTOR:**
   - [src/arquivista/models.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/models.py): adicionado `caminho_relativo: str = ""` após `erro: str | None = None` em `ArticleRecord`.
   - [src/arquivista/extractor.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/extractor.py): adicionado `relative_path: str | None = None` e verificação explícita `if doc.needs_pass: raise ValueError("PDF protegido por senha")`.
   - [src/arquivista/cache.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/cache.py): `ArticleCache` (stdlib `sqlite3` + `json`) indexado por `caminho_completo + size + mtime_ns`, com `get`, `put` (ignorando registros com `erro`), `clear`, `close` e context manager.
   - [src/arquivista/pipeline.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/pipeline.py): `discover_pdfs()` recursivo ordenado por caminho relativo POSIX (case-insensitive `.pdf`).
   - Executado `.venv/bin/pytest -v -W error` → **54 passed in 1.00s** (0 warnings).
