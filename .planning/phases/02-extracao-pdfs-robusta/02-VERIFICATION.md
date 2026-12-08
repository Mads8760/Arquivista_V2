---
phase: 02-extracao-pdfs-robusta
verified: 2026-12-08T14:33:00Z
status: passed
score: 4/4 criteria, 6/6 requirements, 13/13 must-have truths
---

# Relatório de Verificação — Fase 2: Motor de Extração de PDFs Robusto

**Veredito:** **PASSED**

Verificação independente *goal-backward* executada diretamente no workspace `/home/mads/Agente_Arquivista_teste`, validando todos os `must_haves` dos planos `02-01` e `02-02`, os 6 requisitos (`EXTR-01`–`EXTR-06`), os 4 critérios de sucesso do `ROADMAP.md`, a suíte automatizada com warnings promovidos a erro, a higiene do repositório Git, casos de borda adicionais e inspeção linha a linha de todos os arquivos produzidos.

---

## 1. Critérios de Sucesso da Fase 2 (`ROADMAP.md`)

| # | Critério de Sucesso | Status | Evidência Verificada |
|---|---------------------|--------|----------------------|
| 1 | `import pymupdf` usado sem warnings de depreciação e sem `time.sleep` artificial | **PASS** | `src/arquivista/extractor.py` usa exclusivamente `import pymupdf`; `grep -rnE 'import fitz\|from fitz\|time\.sleep' src/ tests/` retornou `0` ocorrências; `.venv/bin/pytest -v -W error` executou `48 passed in 0.55s` sem nenhum warning; verificação AST dedicada em `tests/test_extractor.py` confirma ausência de `fitz` e `sleep`. |
| 2 | Stopwords armazenadas em conjunto único (`frozenset`) sem duplicatas e efetivamente aplicadas na extração de palavras-chave | **PASS** | `STOPWORDS` em `src/arquivista/stopwords.py` é `frozenset` com `172` termos únicos já normalizados (`all(w == normalize_text(w) for w in STOPWORDS)`), importado e aplicado em `extract_keywords()` (`src/arquivista/parsing.py:199-201`), comprovado em testes unitários e integrados (`"Pesquisa"`, `"Artigo"`, `"de"` filtrados). |
| 3 | Testes automatizados validam extração correta de títulos com cabeçalho de revista/metadado sujo, autores com acentos (`João`, `Mônica`, `André`), anos válidos (`int \| None`), palavras-chave em múltiplas linhas e resumo/abstract | **PASS** | `tests/test_parsing.py` (34 testes) e `tests/test_extractor.py` (9 testes integrados sobre PDFs sintéticos PyMuPDF) validam título em 2 linhas com cabeçalho `ISSN`/`v. 29, 2024` e metadado `"Microsoft Word - rascunho.docx"`, autores acentuados (`João da Silva`, `Mônica Andrade`, `André Luís`, `César Moura`) com metadados sujos (`samsung`, `Windows User`), notas de rodapé/e-mail e filtro institucional, `ano: int \| None`, palavras-chave multi-linha com siglas (`U.S.A.`, `Ph.D.`) e `Resumo`/`Abstract`. |
| 4 | PDFs com erro/corrompidos retornam erro estruturado sem interromper o lote | **PASS** | `extract_pdf_metadata()` captura exceções e devolve `ArticleRecord(..., titulo="Erro na leitura", autor="", ano=None, palavras_chave=(), resumo="", erro=str(exc))`; testado com PDF corrompido (`b"not a valid pdf"`), PDF 0-byte (`b""`), lote misto em `extract_folder()` (2 válidos + 1 corrompido + 1 `.txt` ignorado), e verificado em sondagem extra com PDF criptografado por senha e caminho inexistente. |

---

## 2. Verificação de Requisitos (`REQUIREMENTS.md`)

| Requisito | Descrição Resumida | Status | Evidência |
|-----------|--------------------|--------|-----------|
| **EXTR-01** | Migrar para `import pymupdf`, remover `time.sleep` e substituir `PALAVRAS_CHAVE_IGNORAR` por `frozenset` limpo PT/EN realmente aplicado | **PASS** | `src/arquivista/stopwords.py` (`STOPWORDS`: `frozenset` de 172 itens únicos normalizados PT/EN); `src/arquivista/parsing.py` aplica `STOPWORDS` em `extract_keywords()`; `src/arquivista/extractor.py` usa apenas `import pymupdf`; `0` ocorrências de `fitz` ou `time.sleep` em `src/`. |
| **EXTR-02** | Extrair título por heurística de layout/tamanho de fonte da 1ª página e filtrar metadados inválidos | **PASS** | `is_valid_metadata_title()` (`parsing.py:91-102`) rejeita `"Microsoft Word..."`, `"Untitled"`, `.docx`/`.pdf`, `ISSN`, `DOI` e strings curtas; `extract_title_from_layout()` (`extractor.py:74-97`) usa `page.get_text("dict")`, filtra metade superior (`0.55`) e ruído de cabeçalho (`_HEADER_NOISE_RE`), seleciona maior fonte e une linhas contíguas (`>= max_size - 0.5`). |
| **EXTR-03** | Extrair autores com suporte completo a Unicode/acentos, evitando títulos/universidades/departamentos | **PASS** | `is_valid_metadata_author()` (`parsing.py:105-120`) descarta nomes de dispositivo/SO/software/instituições; `extract_authors_from_layout()` (`extractor.py:120-162`) limpa e-mails e dígitos de nota de rodapé, descarta linhas com marcadores institucionais (`_INSTITUTION_LINE_MARKERS`) e valida nomes próprios Unicode com partículas (`_is_unicode_person_name`). |
| **EXTR-04** | Extrair ano priorizando publicação/cabeçalho/rodapé e `creationDate`, validado em `1900 <= ano <= ano_atual + 1` como `int \| None` | **PASS** | `extract_year()` (`parsing.py:131-157`) segue prioridade explícita (1: linha de publicação → 2: `creationDate` `D:YYYY` → 3: fallback de corpo) com faixa `1900 <= candidate <= max_year`; `ArticleRecord.ano` tipado como `int \| None`. Sondagem adicional confirmou bordas exatas (`1899 -> None`, `1900 -> 1900`, `2027 -> 2027`, `2028 -> None` para `current_year=2026`). |
| **EXTR-05** | Extrair palavras-chave multi-linha com separadores `,`/`;`/`•`/`–` preservando siglas com ponto e filtrando stopwords | **PASS** | `extract_keywords()` (`parsing.py:168-205`) ancora rótulo no início da linha, captura até linha em branco ou próxima seção (`_SECTION_BOUNDARY_RE`), divide por `[,;•–—\|]+` (sem quebrar por `.` nem por hífen interno de palavras compostas como `E-learning`/`Pós-graduação`), protege siglas com `_DOTTED_ACRONYM_RE` (`U.S.A.`, `Ph.D.`), remove ponto final de termos comuns e filtra `STOPWORDS` deduplicando com preservação de ordem. |
| **EXTR-06** | Extrair resumo/abstract lendo no máximo as primeiras páginas relevantes com parada antecipada | **PASS** | `extract_abstract()` (`parsing.py:208-232`) extrai `Resumo`/`Abstract` multi-linha normalizando espaços; `extract_pdf_metadata()` (`extractor.py:190-199`) lê página 0 e itera `1..min(len(doc), max_pages)-1` com `break` imediato quando `resumo and palavras_chave`. Validado com spy em `pymupdf.open`: `pages_read == [0]` (parada antecipada) e `pages_read == [0, 1]` (`max_pages=2`). |

---

## 3. Auditoria de `must_haves` dos Planos

### Plano `02-01-PLAN.md` (Wave 1 — 8/8 truths, 4/4 artifacts, 2/2 key_links)
- [x] `STOPWORDS` em `src/arquivista/stopwords.py` é um `frozenset` limpo, deduplicado (172 termos únicos) e normalizado (sem acentos, lowercase) com termos PT/EN acadêmicos.
- [x] `ArticleRecord` em `src/arquivista/models.py` é `@dataclass(frozen=True, slots=True)` com `arquivo`, `caminho_completo`, `titulo`, `autor`, `ano: int | None`, `palavras_chave: tuple[str, ...]`, `resumo: str`, `erro: str | None = None`.
- [x] `is_valid_metadata_title()` rejeita títulos sujos (`""`, `"   "`, `"Untitled"`, `"Microsoft Word - artigo_final.docx"`, `"doc123.pdf"`, `"ISSN 1413-2478"`, `"10.1590/12345"`, `"ab"`) e aceita títulos acadêmicos reais.
- [x] `is_valid_metadata_author()` rejeita autores sujos (`samsung`, `Windows User`, `Administrator`, `Usuário`, `Microsoft Office User`, `Adobe`, instituições) e aceita nomes próprios Unicode reais.
- [x] `extract_year()` prioriza linhas de publicação/cabeçalho/rodapé e `creationDate`, valida `1900 <= ano <= current_year + 1`, ignora `1850`/`2099` e vence datas históricas no título/resumo.
- [x] `extract_keywords()` captura multi-linha até linha em branco ou próxima seção, divide por `,`, `;`, `•`, `–`, `—`, `|`, preserva siglas (`U.S.A.`, `Ph.D.`), limpa ponto final de termos comuns e filtra `STOPWORDS`.
- [x] `extract_abstract()` captura `Resumo`/`Abstract` (mesma linha ou seguintes) até `Palavras-chave`/`Keywords`/`Introdução`/`1.` com espaços normalizados.
- [x] Ciclo TDD estrito (`RED → GREEN → REFACTOR`) evidenciado no commit `6e12c44` e `02-01-SUMMARY.md`, sem código morto.
- [x] **Key links verificados:** `parsing.py` importa e usa `STOPWORDS` e `normalize_text` de `stopwords.py`; `tests/test_parsing.py` instancia e valida `ArticleRecord` de `models.py`.

### Plano `02-02-PLAN.md` (Wave 2 — 5/5 truths, 3/3 artifacts, 4/4 key_links)
- [x] `extract_title_from_layout()` usa `page.get_text("dict")` via `pymupdf` (com normalização `NFKC` para ligaduras tipográficas `ﬁ`/`ﬂ`) selecionando o título pelo maior tamanho de fonte e ignorando cabeçalhos de revista/ISSN/DOI.
- [x] `extract_authors_from_layout()` reconhece autores Unicode acentuados logo abaixo do título, limpa notas de rodapé/e-mails e descarta linhas institucionais.
- [x] `extract_pdf_metadata()` usa exclusivamente `import pymupdf`, respeita `max_pages` com parada antecipada real e prioriza metadados válidos via `is_valid_metadata_title()` / `is_valid_metadata_author()`.
- [x] PDFs corrompidos, vazios ou ilegíveis retornam `ArticleRecord` com `erro` preenchido sem lançar exceção nem interromper o lote.
- [x] `extract_folder()` processa `.pdf` (case-insensitive, ordenados) sem `time.sleep`, com `progress_callback` opcional e lista de `ArticleRecord`.
- [x] **Key links verificados:** `extractor.py` integra `parsing.py`, `stopwords.py` e `models.py`; `tests/test_extractor.py` utiliza a fixture `make_academic_pdf` estendida em `tests/conftest.py` (mantendo `tests/test_foundation.py` 5/5 verde).

---

## 4. Evidências de Execução Real

### 4.1 Suíte `pytest` com warnings como erro
```text
$ .venv/bin/pytest -v -W error
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /home/mads/Agente_Arquivista_teste/.venv/bin/python3
configfile: pyproject.toml
testpaths: tests
collected 48 items

tests/test_extractor.py   (9 passed)
tests/test_foundation.py  (5 passed)
tests/test_parsing.py     (34 passed)

============================== 48 passed in 0.55s ==============================
```

### 4.2 Verificação estática de `fitz` / `time.sleep` e higiene Git
```text
$ grep -rnE 'import fitz|from fitz|time\.sleep' src/
(saída vazia — 0 ocorrências)

$ git status --short -- ':!.planning/'
(saída vazia — árvore limpa fora de .planning/)

$ git log -n 3 --oneline
591ba1e (HEAD -> main) feat(extractor): implement PyMuPDF layout extractor and resilient batch reader
6e12c44 feat(extractor): add ArticleRecord, stopwords, and pure text parsers
95e2121 docs(phase-02): plan Phase 2 — robust PyMuPDF extraction engine
```

### 4.3 Sondagem independente de casos de borda
Verificação adicional executada diretamente contra `arquivista.extractor` e `arquivista.parsing`:
- PDF válido com página em branco → `ArticleRecord(titulo='Título não encontrado', autor='Autor não encontrado', ano=None, palavras_chave=(), resumo='', erro=None)`.
- PDF criptografado por senha (`PDF_ENCRYPT_AES_256`) → `ArticleRecord(titulo='Erro na leitura', ..., erro='document closed or encrypted')` (sem exceção não tratada).
- Arquivo `.pdf` inexistente → `ArticleRecord(titulo='Erro na leitura', ..., erro="no such file: ...")`.
- Palavras-chave compostas com hífen (`E-learning; Pós-graduação; Ensino-aprendizagem; Estado-da-arte.`) → preservadas integralmente sem quebra no hífen (`['E-learning', 'Pós-graduação', 'Ensino-aprendizagem', 'Estado-da-arte']`).
- Palavras-chave separadas por `–` e `—`, e rótulo `Palavras-chave:` em linha isolada → extraídas corretamente.
- `Resumo` seguido de linha em branco antes do corpo → extraído corretamente.
- Limites exatos de ano (`current_year=2026`): `1899 -> None`, `1900 -> 1900`, `2027 -> 2027`, `2028 -> None`.

---

## 5. Inspeção de Código e Cobertura de Execução

Análise via `trace` + `ast` durante a execução de `pytest -q -W error` nos módulos da Fase 2:

| Arquivo | Linhas | Cobertura de Statements (`trace`) | Avaliação |
|---------|--------|-----------------------------------|-----------|
| `src/arquivista/models.py` | 19 | `8/8` (`100%`) | Dataclass imutável com `slots=True`, tipagem estrita (`int \| None`, `tuple[str, ...]`), zero código morto. |
| `src/arquivista/stopwords.py` | 47 | `6/6` (`100%`) | `normalize_text()` e `STOPWORDS` (`frozenset` de 172 termos únicos normalizados). Zero código morto. |
| `src/arquivista/parsing.py` | 232 | `105/110` (`95.5%`) | Parsers puros bem fatorados e legíveis; os 5 statements não exercitados na suíte são guardas defensivas válidas (`len(tokens) < 2`, `len(token) < 2`, linha em branco no resumo). |
| `src/arquivista/extractor.py` | 243 | `116/124` (`93.5%`) | Extrator PyMuPDF enxuto com normalização `NFKC` (ligaduras), parada antecipada real e tratamento resiliente de erro; os 8 statements não exercitados são guardas defensivas (página sem texto, rejeição de tokens não-nome e resumo apenas na pág. 2). |
| `tests/conftest.py` | 91 | — | Fixture `make_academic_pdf` limpa, Unicode-safe (`html.escape` + `<br>`), compatível retroativamente com `test_foundation.py`. |
| `tests/test_parsing.py` | 234 | — | 34 testes unitários determinísticos cobrindo todas as funções puras e casos principais. |
| `tests/test_extractor.py` | 257 | — | 9 testes integrados determinísticos (layout, Unicode, multi-página, spy de parada antecipada, corrompido/0-byte, lote + AST). |

---

## 6. Observações Informativas (Não Bloqueantes)

1. **Duplicata inócua na tupla fonte `_RAW_STOPWORDS` (`stopwords.py`):** A palavra `"as"` aparece listada tanto no bloco de stopwords em português (`"a", "o", "as", "os"`) quanto no bloco em inglês (`"to", "from", "by", "as"`), resultando em 173 entradas na tupla fonte e **172** entradas únicas no `frozenset` público `STOPWORDS`. Não há impacto funcional nem duplicata em `STOPWORDS`.
2. **Limite de tamanho de resumo (`parsing.py`):** `extract_abstract()` encerra em linha em branco ou cabeçalho de seção (`_ABSTRACT_STOP_RE`), comportamento limpo e determinístico; caso futuros PDFs reais tragam um bloco de resumo colado ao texto corrido sem linha em branco nem cabeçalho de seção, pode-se aplicar um teto de caracteres/linhas em ajuste incremental.

---

## Conclusão

A Fase 2 atingiu **100% dos objetivos, requisitos (`EXTR-01`–`EXTR-06`), critérios de sucesso (`4/4`) e `must_haves` (`13/13`)**, com 48 testes passando em `0.55s` sob `-W error`, zero warnings, zero referências a `fitz` ou `time.sleep` e árvore Git limpa.

**Status Final:** `PASSED` — liberado para fechamento da Fase 2 e avanço para a **Fase 3 (Escala, Subpastas e Cache Local SQLite)**.
