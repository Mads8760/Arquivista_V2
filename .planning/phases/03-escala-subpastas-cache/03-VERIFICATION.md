---
phase: 03-escala-subpastas-cache
verified: 2026-12-08T14:49:00Z
status: passed
score: 4/4 criteria, 4/4 requirements, 13/13 must-have truths
---

# Relatório de Verificação — Fase 3: Escala, Subpastas e Cache Local (SQLite)

**Veredito:** **PASSED**

Verificação independente *goal-backward* executada diretamente no workspace `/home/mads/Agente_Arquivista_teste`, validando todos os `must_haves` dos planos `03-01` e `03-02`, os 4 requisitos (`PERF-01`–`PERF-04`), os 4 critérios de sucesso do `ROADMAP.md`, a suíte automatizada com warnings promovidos a erro (`-W error`), detecção explícita de `ResourceWarning` sob `python -X dev -W error` + `gc.collect()`, thread-safety SQLite, cobertura de statements multi-thread, ausência de `fitz`/`time.sleep`, higiene Git e inspeção linha a linha dos arquivos modificados.

---

## 1. Critérios de Sucesso da Fase 3 (`ROADMAP.md`)

| # | Critério de Sucesso | Status | Evidência Verificada |
|---|---------------------|--------|----------------------|
| 1 | Pastas com subpastas aninhadas têm todos os PDFs descobertos com caminho relativo e absoluto corretos | **PASS** | `discover_pdfs()` (`src/arquivista/pipeline.py:45-54`) resolve a pasta raiz, percorre recursivamente via `root.rglob("*")`, filtra arquivos reais `.pdf` (case-insensitive), gera caminhos relativos POSIX (`entry.relative_to(root).as_posix()`) e ordena por `rel_posix.lower()`. `extract_pdf_metadata()` (`src/arquivista/extractor.py:165-230`) popula `caminho_relativo` (default `path.name`) e `caminho_completo`. Comprovado em `tests/test_cache.py` (`2024/educacao/artigo_a.PDF`, `2025/sub/profundo/artigo_b.pdf`, `raiz.pdf`) e `tests/test_pipeline.py`. |
| 2 | Reprocessar uma pasta inalterada lê os metadados do cache SQLite sem reabrir os PDFs; alterar ou adicionar um PDF reprocessa apenas o arquivo alterado | **PASS** | `process_library()` (`src/arquivista/pipeline.py:113-137`) consulta `ArticleCache.get(str(pdf_path), stat.st_size, stat.st_mtime_ns, caminho_relativo=rel_posix)` antes de chamar `extract_pdf_metadata()`. Comprovado por spy em `tests/test_pipeline.py`: 2ª execução inalterada resulta em `from_cache=2`, `from_disk=0` e `extract_calls == []` (0 PDFs reabertos); após alterar `mtime_ns` (`os.utime`) em `a.pdf` e adicionar `novos/c.pdf`, resulta em `from_cache=1`, `from_disk=2` com spy chamado exclusivamente para `[a.pdf, c.pdf]`. |
| 3 | Opção de forçar reprocessamento ignora o cache e atualiza a base SQLite | **PASS** | `ArticleCache.clear()` (`src/arquivista/cache.py:109-112`) apaga todas as entradas quando solicitado; `process_library(..., force_reprocess=True)` (`src/arquivista/pipeline.py:113-137`) ignora `cache.get()`, reextrai todos os PDFs do disco e atualiza a base via `INSERT OR REPLACE` sem apagar entradas de outras pastas no mesmo banco. Comprovado em `test_article_cache_clear_removes_all_entries` e `test_process_library_force_reprocess_ignores_cache_and_updates_sqlite` (com `bib_principal` + `bib_outra` compartilhando o mesmo SQLite). |
| 4 | Worker assíncrono emite eventos de progresso consistentes e respeita sinal de cancelamento (`threading.Event`) | **PASS** | `LibraryWorker` (`src/arquivista/pipeline.py:167-219`) executa `process_library()` em thread daemon, emite `("progress", ProgressEvent)` com origem (`"cache"`, `"disk"` ou `"error"`) e contadores acumulados, seguido de `("done", ProcessingResult)`, `("cancelled", ProcessingResult)` ou `("error", str)`. Cancelamento checado antes de cada PDF (`cancel_event.is_set()`) comprovado deterministicamente por barreira de 2 `threading.Event` em `tests/test_pipeline.py:246-290` (`cancelled=True`, `len(records)==1`, `call_count==1`). |

---

## 2. Verificação de Requisitos (`REQUIREMENTS.md`)

| Requisito | Descrição Resumida | Status | Evidência |
|-----------|--------------------|--------|-----------|
| **PERF-01** | Descobrir PDFs recursivamente em subpastas preservando caminho relativo e caminho completo | **PASS** | `ArticleRecord.caminho_relativo: str = ""` (`models.py:20`), `extract_pdf_metadata(..., relative_path=...)` (`extractor.py:168-173`), `discover_pdfs()` (`pipeline.py:45-54`) retornando `(Path_resolvido, rel_posix)` ordenados e ignorando não-PDFs/pastas vazias. |
| **PERF-02** | Cache local em SQLite indexado por caminho + tamanho + `mtime`, reaproveitando inalterados e reprocessando novos/modificados | **PASS** | `ArticleCache` (`cache.py:27-112`, stdlib `sqlite3` + `json`, zero dependências novas) indexado por `(caminho_completo, size, mtime_ns)`. Preserva `ano: int \| None` e `palavras_chave: tuple[str, ...]`, atualiza `caminho_relativo` opcionalmente no `get()`, ignora registros com `erro` no `put()`, e invalida automaticamente quando `size` ou `mtime_ns` mudam. |
| **PERF-03** | Permitir forçar reprocessamento (limpar/ignorar cache) quando desejado | **PASS** | Suportado em dois níveis: `ArticleCache.clear()` (`cache.py:109-112`) para limpeza integral e `process_library(..., force_reprocess=True)` / `LibraryWorker(..., force_reprocess=True)` (`pipeline.py:61,115,176`) para ignorar leitura e atualizar entradas no SQLite sem afetar outras bibliotecas no mesmo banco. |
| **PERF-04** | Processamento assíncrono em thread com progresso preciso (cache vs. disco vs. erro), resiliência a corrompidos/protegidos e cancelamento gracioso | **PASS** | `ProgressEvent` + `ProcessingResult` + `LibraryWorker` (`pipeline.py:19-42,167-219`). `extractor.py:176-177` checa `doc.needs_pass` gerando `"PDF protegido por senha"`; `pipeline.py:96-111` trata `OSError` em `stat()`; testado com PDF válido + corrompido + criptografado AES-256 + desaparecido (`OSError`), thread worker real com 2 runs SQLite consecutivos e cancelamento determinístico + erros `FileNotFoundError`/`NotADirectoryError`. |

---

## 3. Auditoria de `must_haves` dos Planos

### Plano `03-01-PLAN.md` (Wave 1 — 7/7 truths, 6/6 artifacts, 2/2 key_links)
- [x] `ArticleRecord` inclui `caminho_relativo: str = ''` mantendo 100% de compatibilidade com todos os 48 testes das Fases 1–2, e `extract_pdf_metadata()` aceita `relative_path` opcional (default `path.name`).
- [x] `discover_pdfs(root_folder)` encontra recursivamente todos os `.pdf` (case-insensitive) em subpastas aninhadas, retornando pares ordenados `(caminho_absoluto, caminho_relativo_posix)` e ignorando arquivos não-PDF.
- [x] `ArticleCache` (stdlib `sqlite3` + `json`) persiste e recupera `ArticleRecord` por `(caminho_completo, size, mtime_ns)`, preservando `ano: int | None` e `palavras_chave: tuple[str, ...]`.
- [x] Alterar `size` ou `mtime_ns` invalida automaticamente o hit de cache (`get()` retorna `None`).
- [x] Registros com erro (`record.erro is not None`) não são gravados no cache.
- [x] `ArticleCache.clear()` apaga todas as entradas do cache (`PERF-03`).
- [x] Ciclo TDD estrito (`RED → GREEN → REFACTOR`) evidenciado em `03-01-SUMMARY.md` e commit atômico `5fe327c`.
- [x] **Artifacts e key_links verificados:** `src/arquivista/cache.py`, `src/arquivista/pipeline.py`, `src/arquivista/models.py`, `src/arquivista/extractor.py`, `tests/test_cache.py`, `tests/conftest.py` (`subdir` em `make_academic_pdf`); links `cache.py → models.py` e `extractor.py → models.py` íntegros.

### Plano `03-02-PLAN.md` (Wave 2 — 6/6 truths, 2/2 artifacts, 2/2 key_links)
- [x] `process_library()` descobre PDFs recursivamente, reaproveita inalterados do `ArticleCache` sem reabrir PDFs via `pymupdf` e reprocessa apenas arquivos novos ou modificados (`size`/`mtime_ns`).
- [x] `process_library(..., force_reprocess=True)` ignora leitura do cache para a pasta processada, reextrai tudo do disco e atualiza o SQLite via `INSERT OR REPLACE` sem apagar entradas de outras pastas no mesmo banco.
- [x] `ProgressEvent` reporta `current`, `total`, `arquivo`, `caminho_relativo`, `source` (`'cache'`, `'disk'`, `'error'`) e contadores acumulados (`from_cache`, `from_disk`, `errors`).
- [x] PDFs corrompidos, protegidos por senha (`doc.needs_pass`) ou com erro de `stat()` (`OSError`) geram `ArticleRecord` com `erro` e incrementam `errors` sem interromper o lote.
- [x] `process_library()` e `LibraryWorker` respeitam `threading.Event` de cancelamento gracioso e emitem `("cancelled", ProcessingResult)` com os registros já processados.
- [x] `LibraryWorker` abre e fecha `ArticleCache` dentro da própria thread worker (via `ExitStack`, sem compartilhar conexões `sqlite3` entre threads), publica eventos estruturados em `queue.Queue` e encerra a thread sem vazamento.
- [x] **Artifacts e key_links verificados:** `src/arquivista/pipeline.py` e `tests/test_pipeline.py`; links `pipeline.py → cache.py` e `pipeline.py → extractor.py` íntegros; commit atômico `1a37854`.

---

## 4. Evidências de Execução Real

### 4.1 Suíte `pytest` com warnings como erro
```text
$ .venv/bin/pytest -v -W error
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /home/mads/Agente_Arquivista_teste/.venv/bin/python3
configfile: pyproject.toml
testpaths: tests
collected 60 items

tests/test_cache.py       (6 passed)
tests/test_extractor.py   (9 passed)
tests/test_foundation.py  (5 passed)
tests/test_parsing.py     (34 passed)
tests/test_pipeline.py    (6 passed)

============================== 60 passed in 1.94s ==============================
```

### 4.2 Verificação estática de `fitz`, `time.sleep`, dependências e higiene Git
```text
$ grep -rnE 'import fitz|from fitz|time\.sleep' src/
(saída vazia — 0 ocorrências)

$ grep -rnE 'time\.sleep' tests/
(saída vazia — 0 ocorrências)

$ git status --short -- ':!.planning/'
(saída vazia — árvore limpa fora de .planning/)

$ git diff c01783c..HEAD -- requirements.txt pyproject.toml
(saída vazia — zero novas dependências externas)

$ git log -n 4 --oneline
1a37854 (HEAD -> main) feat(pipeline): add cached recursive library processor and cancellable worker
5fe327c feat(cache): add recursive PDF discovery and SQLite ArticleCache
b41ce79 docs(phase-03): plan Phase 3 — recursive subfolders, SQLite cache, and cancellable worker
c01783c docs(phase-02): complete and verify Phase 2
```

### 4.3 Verificação de vazamento SQLite (`ResourceWarning`), thread-safety e casos de borda
Executada sondagem independente sob `PYTHONPATH=src .venv/bin/python -X dev -W error` com `gc.collect()` explícito exercitando:
- `process_library(root, cache_path=db)` (1ª execução disco + 2ª execução cache);
- `process_library(root, cache_path=db, cancel_event=pre_set_event)` (cancelamento imediato antes do 1º PDF fechando `ArticleCache` via `ExitStack`);
- `process_library(empty_dir, cache_path=db)` (pasta vazia retornando `total=0`, `cancelled=False`);
- `process_library(root, cache_path=None)` (execução sem cache);
- `LibraryWorker(root, queue, cache_path=db)` em thread daemon seguida de `join()` e `gc.collect()`.

**Resultado:** `GC_RESOURCE_CHECK_OK` — exit code `0`, **0 `ResourceWarning`**, **0 erros cross-thread SQLite**, fechamento determinístico de conexões em todos os caminhos (sucesso, cancelamento, pasta vazia e erro).

---

## 5. Inspeção de Código e Cobertura de Declarações

Medição real via `trace.Trace` com `threading.settrace(tracer.globaltrace)` + análise AST durante `pytest -q -W error`:

| Arquivo | Linhas | Cobertura de Statements (`trace` multi-thread) | Avaliação |
|---------|--------|------------------------------------------------|-----------|
| `src/arquivista/cache.py` | 112 | `35/35` (`100.0%`, `missed=[]`) | Enxuto, stdlib pura (`sqlite3` + `json`), context manager limpo, `INSERT OR REPLACE`, ignora registros com erro e preserva tipos exatos (`int \| None`, `tuple[str, ...]`). |
| `src/arquivista/pipeline.py` | 219 | `100/100` (`100.0%`, `missed=[]`) | Descoberta recursiva ordenada, `ExitStack` fechando `ArticleCache` deterministicamente, tratamento de `OSError` em `stat()`, `force_reprocess` sem colateral em outras pastas e `LibraryWorker` thread-safe cancelável. |
| `src/arquivista/models.py` | 20 | `100%` | Adição retrocompatível de `caminho_relativo: str = ""` ao final de `ArticleRecord`. |
| `src/arquivista/extractor.py` | 253 | — | `relative_path` opcional preenchido em sucesso e erro + checagem explícita `if doc.needs_pass: raise ValueError("PDF protegido por senha")`. |
| `tests/test_cache.py` | 163 | — | 6 testes unitários determinísticos cobrindo `discover_pdfs`, `relative_path`, persistência/reabertura SQLite, invalidação por `size`/`mtime_ns`, skip de erros e `clear()`. |
| `tests/test_pipeline.py` | 306 | — | 6 testes integrados determinísticos (0 `time.sleep`) cobrindo cache hit sem reabertura via spy, reprocessamento parcial (`os.utime`), `force_reprocess` multi-pasta, resiliência (corrompido/AES-256/`OSError`), worker multi-thread e cancelamento por barreira de 2 eventos. |

---

## 6. Observações Informativas (Não Bloqueantes)

1. **Concorrência de escrita SQLite (`cache.py`):** `ArticleCache` utiliza modo padrão do `sqlite3` (adequado para execução de 1 `LibraryWorker` por vez na UI desktop). Caso em versões futuras múltiplos workers gravem simultaneamente no mesmo arquivo `.sqlite3`, habilitar `PRAGMA journal_mode=WAL` evitará contenção de lock.
2. **Ciclo de vida de instância única do `LibraryWorker` (`pipeline.py`):** `LibraryWorker` foi projetado para uso *one-shot* (uma instância por processamento). Na Fase 5 (UI CustomTkinter), ao iniciar um novo escaneamento, deve-se cancelar o worker anterior e instanciar um novo `LibraryWorker` em vez de chamar `start()` duas vezes na mesma instância.

---

## Conclusão

A Fase 3 atingiu **100% dos objetivos, requisitos (`PERF-01`–`PERF-04`), critérios de sucesso (`4/4`) e `must_haves` (`13/13`)**, com **60 testes passando em 1.94s** sob `-W error`, **100% de cobertura de statements** em `cache.py` (`35/35`) e `pipeline.py` (`100/100`), zero vazamentos SQLite (`ResourceWarning`), zero ocorrências de `fitz` ou `time.sleep`, zero dependências novas e árvore Git limpa.

**Status Final:** `PASSED` — liberado para fechamento da Fase 3 e avanço para a **Fase 4 (Motor de Busca, Filtros e Análises do Archie)**.
