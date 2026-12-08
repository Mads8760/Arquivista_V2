# Summary — Plano 02-02 (Extrator de Layout PyMuPDF e Leitura Resiliente em Lote)

- **Fase:** `02-extracao-pdfs-robusta`
- **Plano:** `02-02-PLAN.md` (Wave 2)
- **Status:** Concluído
- **Commit:** `591ba1e` — `feat(extractor): implement PyMuPDF layout extractor and resilient batch reader`

## O Que Foi Executado
1. **Extensão da Fixture e TDD RED:**
   - [tests/conftest.py](file:///home/mads/Agente_Arquivista_teste/tests/conftest.py): `make_academic_pdf` estendida com `\n → <br>`, `header_text`, `institution_lines` e `extra_pages` (zero regressão confirmada em `tests/test_foundation.py`: 5/5 passando).
   - [tests/test_extractor.py](file:///home/mads/Agente_Arquivista_teste/tests/test_extractor.py): 9 casos de teste cobrindo título multi-linha + cabeçalho de revista/metadado sujo, autores Unicode + metadados sujos (`samsung`/`Windows User`) + limpeza de notas de rodapé/e-mail + filtro de instituições, palavras-chave multi-linha na página 2, spy real de parada antecipada (`pages_read == [0]`) e limite `max_pages=2` (`pages_read == [0, 1]`), PDFs corrompidos/0-byte e lote `extract_folder` com verificação AST de ausência de `fitz`/`sleep`.
   - Confirmado estado RED (`9 failed` especificamente por `ModuleNotFoundError: No module named 'arquivista.extractor'`).
2. **TDD GREEN & REFACTOR (Bugs reais descobertos pelos testes):**
   - [src/arquivista/extractor.py](file:///home/mads/Agente_Arquivista_teste/src/arquivista/extractor.py): implementado com `import pymupdf` (zero `fitz`, zero `time.sleep`), extração de título por maior tamanho de fonte na metade superior, autores Unicode sem instituições, e parada antecipada real de leitura de páginas.
   - **Descoberta 1 (Ligaduras Unicode em PDFs):** PyMuPDF emitiu ligadura tipográfica `ﬁ` (`Eﬁciência`). Aplicado `unicodedata.normalize("NFKC", ...)` na leitura de texto/spans, normalizando ligaduras (`ﬁ`, `ﬂ`, `ﬀ`) enquanto preserva todos os acentos PT-BR.
   - **Descoberta 2 (Falso-positivo de `Palavras-Chave` no título):** O título `"Artigo Sem Palavras-Chave Iniciais"` acionou `_KEYWORDS_LABEL_RE.search(...)` em `parsing.py`. Refinado para exigir rótulo ancorado no início da linha (`^`) seguido de delimitador explícito (`:`/`-`/`–`/`—`) ou fim de linha.
   - Executado `.venv/bin/pytest -v -W error` → **48 passed in 0.60s** (0 warnings, 0 referências a `fitz` ou `time.sleep` em `src/`).
