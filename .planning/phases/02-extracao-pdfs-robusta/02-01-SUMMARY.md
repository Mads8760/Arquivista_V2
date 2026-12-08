# Summary — Plano 02-01 (Modelo de Dados, Stopwords e Parsers Puros)

- **Fase:** `02-extracao-pdfs-robusta`
- **Plano:** `02-01-PLAN.md` (Wave 1)
- **Status:** Concluído
- **Commit:** `6e12c44` — `feat(extractor): add ArticleRecord, stopwords, and pure text parsers`

## O Que Foi Executado
1. **TDD RED (`tests/test_parsing.py`):**
   - Criados 34 casos de teste unitários cobrindo `normalize_text`, `STOPWORDS`, `ArticleRecord`, `is_valid_metadata_title`, `is_valid_metadata_author`, `extract_year`, `extract_keywords` e `extract_abstract`.
   - Confirmado estado RED (`34 failed` especificamente por `ModuleNotFoundError: No module named 'arquivista.(models|stopwords|parsing)'`).
2. **TDD GREEN & REFACTOR:**
   - [src/arquivista/models.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/models.py): dataclass imutável `ArticleRecord` com `ano: int | None`, `palavras_chave: tuple[str, ...]`, `resumo: str` e `erro: str | None = None`.
   - [src/arquivista/stopwords.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/stopwords.py): `normalize_text()` (remoção de acentos + lowercase + colapso de espaços) e `STOPWORDS` (`frozenset` deduplicado PT/EN já normalizado).
   - [src/arquivista/parsing.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/parsing.py): validadores de metadados (`is_valid_metadata_title`, `is_valid_metadata_author`), extração de ano por prioridade (linha de publicação → `creationDate` → fallback de corpo, validando `1900 <= ano <= current_year + 1`), palavras-chave multi-linha protegendo siglas com ponto (`U.S.A.`, `Ph.D.`) e filtrando `STOPWORDS`, e extração de `Resumo`/`Abstract`.
   - Executado `.venv/bin/pytest -v -W error` → **39 passed in 0.22s** (zero warnings).
