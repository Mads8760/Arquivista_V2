---
phase: 04-busca-filtros-analises
verified: 2026-12-08T15:13:45Z
status: passed
score: 5/5 criteria, 8/8 requirements, 11/11 must-have truths
---

# Relatório de Verificação — Fase 4: Motor de Busca, Filtros e Análises do Archie

**Veredito:** **PASSED**

Verificação independente *goal-backward* (com ciclo de correção e re-verificação após `GAP-01`, commit `abb5353`) executada diretamente no workspace `/home/mads/Agente_Arquivista_teste`, validando todos os `must_haves` dos planos `04-01` e `04-02`, os 8 requisitos (`SRCH-01`–`SRCH-05`, `ANLZ-01`–`ANLZ-03`), os 5 critérios de sucesso do `ROADMAP.md`, a suíte automatizada sob `-W error` (`Pandas 3.1.2`), cobertura de declarações via `trace.Trace`, análise AST estática (ausência de `subprocess.run` em `opener.py` e ausência de imports de UI em `search.py`/`opener.py`/`analytics.py`), higiene Git e sondagens independentes de casos de borda.

---

## 1. Critérios de Sucesso da Fase 4 (`ROADMAP.md`)

| # | Critério de Sucesso | Status | Evidência Verificada |
|---|---------------------|--------|----------------------|
| 1 | Buscas por título/autor/palavra-chave aceitam caracteres especiais (`(`, `[`, `+`) sem erro e ignoram acentos/maiúsculas | **PASS** | `src/arquivista/search.py:120-124,143-163` usa `normalize_text()` + `str.contains(..., regex=False)` e busca literal `term in normalize_text(kw)` com máscara `dtype=bool`. Validado em `tests/test_search.py:72-150` e sondagem extra com `(`, `)`, `[`, `]`, `+`, `*`, `?` sem `re.error` e com normalização PT-BR (`educacao` → `Educação`, `joao` → `João`). |
| 2 | Filtro de ano aceita ano exato (`2023`) e intervalo (`2020-2024`), retornando erro de validação amigável em entradas inválidas | **PASS** | `parse_year_filter()` (`src/arquivista/search.py:95-117`) aceita vazio (`None`), `^\d{4}$`, `^(\d{4})\s*[-–]\s*(\d{4})$` (com `start <= end`), e lança `ValueError` amigável em PT-BR para entradas inválidas (`abc`, `2024-2020`, `202`, `2020-2024-2025`, `2020-`), inclusive quando `df.empty`. Validado em `tests/test_search.py:152-180`. |
| 3 | Ordenação por coluna (incluindo `ano` numérico com nulos no fim) persiste no conjunto filtrado e reflete fielmente no CSV exportado (`utf-8-sig`) | **PASS** | `sort_articles()` (`search.py:180-196`) e `export_articles_csv()` (`search.py:199-210`) preservam `Int64`, `na_position="last"` real (tanto crescente quanto decrescente em `ano`, colunas textuais e `palavras_chave`), ordem exata das linhas, `palavras_chave` formatadas com `", "` sem quebrar string única e BOM UTF-8 (`b"\xef\xbb\xbf"`). Após correção de `GAP-01` (`abb5353`), filtros combinados que zeram as linhas (`titulo`/`autor`/`ano` + `palavras_chave`) preservam todas as 9 colunas (`COLUMNS`) e `Int64`, encadeando `filter_articles → sort_articles → export_articles_csv` sem erro. |
| 4 | Serviço de abertura de arquivo usa estratégia não bloqueante (`os.startfile` / `Popen`) com caminho completo validado | **PASS** | `open_pdf()` (`src/arquivista/opener.py:11-22`) valida `path.is_file()` lançando `FileNotFoundError` em PT-BR para ausentes/diretórios, e despacha `os.startfile` (`win32`), `subprocess.Popen(["open", ...])` (`darwin`) e `subprocess.Popen(["xdg-open", ...])` (Linux). AST confirma ausência de `subprocess.run`/`os.system`/`call`. |
| 5 | Módulo analítico calcula Top termos, Top pares co-ocorrentes e sugestões de temas/lacunas de pesquisa com resultados determinísticos testados | **PASS** | `src/arquivista/analytics.py` entrega `count_term_frequencies()`, `analyze_cooccurrence()` e `suggest_research_topics()` 100% puros, determinísticos (validados inclusive sob permutação/inversão da ordem de entrada), com frequência documental intra-artigo, rótulo canônico determinístico, remoção de `STOPWORDS`, exclusão de registros com `erro`, exclusão comprovada de pares co-ocorrentes (`>= 2`) das lacunas, balanceamento anti-*starvation* e concordância singular/plural (`"1 artigo"` / `"3 artigos"`). |

---

## 2. Verificação de Requisitos (`REQUIREMENTS.md`)

| Requisito | Descrição Resumida | Status | Evidência |
|-----------|--------------------|--------|-----------|
| **SRCH-01** | Busca literal segura (`regex=False`) em título, autor e palavra-chave sem erros em `(`, `)`, `[`, `+`, `*` | **PASS** | `search.py:120-124,143-163`, testado em `test_filter_articles_handles_regex_special_chars_literally` e sondagem com `?`, `[`, `]`, `+`, `*`. |
| **SRCH-02** | Filtros textuais insensíveis a maiúsculas e acentos (`educacao` → `Educação`, `joao` → `João`) | **PASS** | `search.py:13,120-124,143-163` reutiliza `normalize_text()` de `arquivista.stopwords`; validado em `test_filter_articles_is_accent_and_case_insensitive_and_handles_edge_cases`. |
| **SRCH-03** | Filtro de ano com validação amigável aceitando ano exato (`2023`) ou intervalo (`2020-2024`), sem falhar em vazios/inválidos | **PASS** | `search.py:95-117,128,139-141`; `ano` em `Int64`, `format_year()` sem `.0`/`nan`, validação executada antes do retorno antecipado de `df.empty`. |
| **SRCH-04** | Persistir ordenação no DataFrame filtrado garantindo que exportação CSV (`utf-8-sig`) respeite filtros, ordenação e colunas | **PASS** | `search.py:143-210`: preserva todas as 9 colunas + `Int64` mesmo em combinações com 0 linhas (`GAP-01` resolvido em `abb5353`), ordenação persistida em `sort_articles` (inclusive `palavras_chave`), e exportação `utf-8-sig` validada byte a byte e por releitura em `tests/test_search.py:136-150,215-255`. |
| **SRCH-05** | Abrir PDF selecionado de forma não bloqueante (`os.startfile` / `subprocess.Popen`) usando caminho real (incluindo subpastas) | **PASS** | `opener.py:11-22` (100% cobertura), testado com subpasta aninhada `2024/subpasta/artigo.pdf`, `win32`/`darwin`/`linux` e checagem AST sem `subprocess.run`. |
| **ANLZ-01** | Contagem de frequência de termos normalizada (sem acentos, case-insensitive, sem stopwords) | **PASS** | `analytics.py:25-78`: frequência documental por artigo, `normalize_text()` + `STOPWORDS`, desempate canônico (`"Educação"` > `"EDUCAÇÃO"` > `"educacao"`), ordenação `(-count, norm_key)`. |
| **ANLZ-02** | Análise de co-ocorrência de palavras-chave (Top pares que aparecem juntos nos artigos) | **PASS** | `analytics.py:80-99`: deduplicação intra-artigo via `set` + `combinations(sorted_keys, 2)` (sem auto-pares nem dupla contagem), ordenação `(-count, pair)`. |
| **ANLZ-03** | Sugestão de temas e lacunas de pesquisa do Archie separada da UI e 100% testável | **PASS** | `analytics.py:102-185`: `ResearchSuggestion` imutável (`lacuna`/`emergente`/`aprofundamento`), top 5 frequentes (`count >= 2`) com co-ocorrência `< 2` (exclusão de pares `>= 2` coberta em `tests/test_analytics.py:118-128`), reserva do 1º slot por categoria anti-*starvation*, concordância singular/plural (`1 artigo` vs `3 artigos`), determinístico e sem imports de UI. |

---

## 3. Auditoria de `must_haves` dos Planos

### Plano `04-01-PLAN.md` (Wave 1 — 6/6 truths, 3/3 artifacts, 2/2 key_links)
- [x] `records_to_dataframe()` converte `ArticleRecord` em DataFrame com coluna `ano` em dtype anulável `Int64` (inclusive vazio) e `format_year()` formata inteiros sem `'.0'` e nulos como `''` (nunca `'nan'`).
- [x] `filter_articles()` realiza busca literal segura (`regex=False` / substring normalizada), sem erros ao digitar `'('`, `')'`, `'['`, `'+'`, `'*'` em título, autor ou palavra-chave.
- [x] Todos os filtros textuais (título, autor e palavra-chave) são insensíveis a maiúsculas e acentos via `normalize_text()`.
- [x] `parse_year_filter()` e `filter_articles()` aceitam ano exato (`'2023'`) e intervalo (`'2020-2024'` / `'2020–2024'`), ignoram entrada vazia e lançam `ValueError` amigável em PT-BR para entradas inválidas.
- [x] `sort_articles()` ordena numericamente `ano` e alfabeticamente sem acentos as colunas textuais/tuplas preservando `pd.NA` (nulos no fim em ambos os sentidos), mantendo integridade de colunas mesmo após filtros combinados com 0 linhas, e `export_articles_csv()` grava em UTF-8 com BOM (`utf-8-sig`) preservando filtros, ordenação e colunas exatas.
- [x] `open_pdf()` valida existência do arquivo (`FileNotFoundError` em PT-BR) e abre de forma não bloqueante (`os.startfile` no Windows, `subprocess.Popen` no macOS e Linux).
- [x] **Artifacts e key_links verificados:** `src/arquivista/search.py`, `src/arquivista/opener.py`, `tests/test_search.py`; links `search.py → stopwords.py` (`normalize_text`) e `search.py → models.py` (`ArticleRecord`) íntegros; commits `b470480` + `abb5353`.

### Plano `04-02-PLAN.md` (Wave 2 — 5/5 truths, 2/2 artifacts, 2/2 key_links)
- [x] `count_term_frequencies()` agrega palavras-chave por frequência documental (deduplicando no mesmo artigo), normalizadas sem acentos/case-insensitive, filtra `STOPWORDS`, escolhe rótulo canônico determinístico e ordena por `(-contagem, termo_normalizado)`.
- [x] `analyze_cooccurrence()` calcula Top pares co-ocorrentes deduplicados por artigo (sem auto-pares nem dupla contagem) ordenados deterministicamente por `(-contagem, par)`.
- [x] `suggest_research_topics()` gera `ResearchSuggestion` (`lacuna` | `emergente` | `aprofundamento`) 100% determinísticas, restringindo lacunas aos top 5 frequentes (`count >= 2`) com co-ocorrência `< 2` e reservando o 1º slot de cada categoria não vazia antes de preencher até `max_suggestions`.
- [x] Registros com erro (`record.erro is not None`) e acervos vazios/sem palavras-chave são ignorados graciosamente (retornando `[]`).
- [x] Todo código é 100% desacoplado de Tkinter/CustomTkinter/Matplotlib e seguiu TDD estrito; commits `a5eb4ec` + `abb5353`.
- [x] **Artifacts e key_links verificados:** `src/arquivista/analytics.py`, `tests/test_analytics.py`; links `analytics.py → stopwords.py` (`normalize_text`, `STOPWORDS`) e `analytics.py → models.py` (`ArticleRecord`) íntegros.

---

## 4. Evidências de Execução Real (Pós-Correção `abb5353`)

### 4.1 Suíte `pytest` com warnings como erro (`Pandas 3.1.2`)
```text
$ .venv/bin/pytest -v -W error
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /home/mads/Agente_Arquivista_teste/.venv/bin/python3
configfile: pyproject.toml
testpaths: tests
collected 77 items

tests/test_analytics.py   (5 passed)
tests/test_cache.py       (6 passed)
tests/test_extractor.py   (9 passed)
tests/test_foundation.py  (5 passed)
tests/test_parsing.py     (34 passed)
tests/test_pipeline.py    (6 passed)
tests/test_search.py      (12 passed)

============================== 77 passed in 2.83s ==============================
```

### 4.2 Higiene Git, dependências e auditoria AST estática
```text
$ git status --short -- ':!.planning/'
(saída vazia — árvore limpa fora de .planning/)

$ git diff a6508c8..HEAD -- requirements.txt pyproject.toml
(saída vazia — zero novas dependências externas)

$ git log -n 4 --oneline
abb5353 (HEAD -> main) fix(search,analytics): preserve columns on empty combined filters and fix singular wording
a5eb4ec feat(analytics): add term frequencies, co-occurrence, and research topic suggestions
b470480 feat(search): add accent-insensitive filters, sorting, CSV export, and non-blocking PDF opener
6270d49 docs(phase-04): plan Phase 4 — search, filters, CSV export, opener, and Archie analytics
```

Verificação AST executada sobre `search.py`, `opener.py` e `analytics.py`:
- `arquivista.search`, `arquivista.opener`, `arquivista.analytics`: **0 imports de UI** (`tkinter`, `customtkinter`, `matplotlib`, `seaborn`, `PIL`, `PyQt*`, `PySide*`).
- `arquivista.opener`: **0 chamadas bloqueantes** (`subprocess.run`, `os.system`, `call`, `check_call`, `check_output`).

### 4.3 Resolução Confirmada de `GAP-01`, `OBS-01` e `OBS-02`
Re-executadas todas as 6 combinações de filtro com resultado intermediário vazio (`titulo+autor`, `titulo+ano`, `titulo+kw`, `autor+kw`, `ano+kw`, `titulo+autor+ano+kw`) encadeadas com `sort_articles(..., "ano", ascending=False)` e `export_articles_csv(...)` sob `.venv/bin/python -W error` (`Pandas 3.1.2`):
- **GAP-01 (`search.py:143-162`):** todas as 6 combinações retornam `shape=(0, 9)`, `list(r.columns) == list(COLUMNS)`, `dtype(ano) == "Int64"`, ordenam sem erro e exportam CSV `utf-8-sig` válido com cabeçalho completo de `EXPORT_COLUMNS`.
- **OBS-01:** `sort_articles(df, "palavras_chave")` testado em `tests/test_search.py:148-149` (levando `search.py` a **100% de cobertura**); exclusão de pares co-ocorrentes (`>= 2`) em `suggest_research_topics()` testada em `tests/test_analytics.py:118-128` (cobrindo linhas `118-119` de `analytics.py`).
- **OBS-02 (`analytics.py:163-164`):** concordância singular/plural validada em `tests/test_analytics.py:113,129-133` e sondagem independente (`"presente em 1 artigo)."` / `"presente em 3 artigos)."`).

---

## 5. Cobertura de Declarações e Inspeção de Código

Medição real via `trace.Trace` + análise AST durante `pytest -q tests/test_search.py tests/test_analytics.py` (`Python 3.12.3`, `Pandas 3.1.2`):

| Arquivo | Linhas | Cobertura de Statements (`trace`) | Linhas não cobertas | Avaliação |
|---------|--------|-----------------------------------|---------------------|-----------|
| `src/arquivista/search.py` | 210 | `102/102` (`100.0%`) | `[]` | 100% coberto, zero warnings Pandas 3.1, seguro em filtros combinados vazios e heterogeneidade de `palavras_chave`. |
| `src/arquivista/opener.py` | 22 | `14/14` (`100.0%`) | `[]` | 100% coberto, enxuto, não bloqueante e multiplataforma. |
| `src/arquivista/analytics.py` | 185 | `80/82` (`97.6%`) | `74, 87` (`if top_n <= 0: return []`) | Algoritmo puro, determinístico (invariante à ordem de entrada), sem warnings e sem acoplamento de UI. As 2 linhas restantes são guardas defensivos `top_n <= 0`, ambos validados na sondagem independente. |
| `tests/test_search.py` | 298 | — | — | 12 testes determinísticos cobrindo `SRCH-01..05`, regressão `GAP-01`, ordenação em `palavras_chave` e checagem AST. |
| `tests/test_analytics.py` | 162 | — | — | 5 testes determinísticos cobrindo `ANLZ-01..03`, exclusão de co-ocorrência `>= 2` em lacunas, singular/plural e checagem AST. |

---

## Conclusão

A Fase 4 atingiu **100% dos objetivos, requisitos (`SRCH-01`–`SRCH-05`, `ANLZ-01`–`ANLZ-03`), critérios de sucesso (`5/5`) e `must_haves` (`11/11`)**, com **77 testes passando em 2.83s** sob `-W error` (`Pandas 3.1.2`), **100% de cobertura** em `search.py` (`102/102`) e `opener.py` (`14/14`), **97.6%** em `analytics.py` (`80/82`), zero warnings, zero imports de UI, zero chamadas bloqueantes em `opener.py`, zero dependências novas e árvore Git limpa.

**Status Final:** `PASSED` — liberado para fechamento da Fase 4 e avanço para a **Fase 5 (Nova Interface Desktop em CustomTkinter e Visualizações)**.
