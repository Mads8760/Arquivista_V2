# Summary — Plano 04-01 (Busca, Filtros, Ordenação, Exportação CSV e Opener)

- **Fase:** `04-busca-filtros-analises`
- **Plano:** `04-01-PLAN.md` (Wave 1)
- **Status:** Concluído
- **Commit:** `b470480` — `feat(search): add accent-insensitive filters, sorting, CSV export, and non-blocking PDF opener`

## O Que Foi Executado
1. **TDD RED (`tests/test_search.py`):**
   - Criados 12 casos de teste cobrindo `SRCH-01..05` (incluindo caracteres especiais regex `(`, `[`, `+`, `*`, acentos PT-BR, intervalo/exato de anos + validação amigável, `Int64`/`format_year`, ordenação com `na_position="last"` real em colunas de texto e ano, exportação CSV `utf-8-sig` respeitando filtros/ordenação, `df.empty`, heterogeneidade de `palavras_chave`, não-mutação do DataFrame e abertura não bloqueante multiplataforma em subpasta aninhada + checagem AST sem `subprocess.run`).
   - Confirmado estado RED (`12 failed` especificamente por `ModuleNotFoundError: No module named 'arquivista.(search|opener)'`).
2. **TDD GREEN & REFACTOR:**
   - [src/arquivista/search.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/search.py): `FilterCriteria`, `records_to_dataframe`, `format_year`, `parse_year_filter`, `filter_articles`, `sort_articles` (com `pd.Series(..., dtype="string")` preservando `pd.NA`), `export_articles_csv` (`utf-8-sig`).
   - [src/arquivista/opener.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/opener.py): `open_pdf` não bloqueante (`os.startfile` no Windows, `subprocess.Popen` no macOS/Linux) validando existência do arquivo.
   - Executado `.venv/bin/pytest -v -W error` → **72 passed in 4.05s** (0 warnings).
