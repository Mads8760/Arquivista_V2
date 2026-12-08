# Project State — Agente Arquivista v2.0

## Posição Atual

- **Milestone:** v2.0
- **Fase atual:** Fase 2 concluída (`PASSED`) — pronto para planejar Fase 3
- **Plano atual:** —
- **Status:** Fase 2 concluída e verificada (`02-VERIFICATION.md`: `PASSED`)
- **Última atividade:** 2026-12-08 — Execução e verificação independente da Fase 2 (`6e12c44`, `591ba1e`, 48/48 testes passando sem warnings).

Progresso geral: `[███░░░░░░░] 33% (2/6 fases)`

## Decisões Registradas

- **UI v2.0:** CustomTkinter (`6.0.0` instalado na `.venv`; desktop Python offline, empacotável em `.exe`).
- **Motor PDF:** PyMuPDF fixado em `>=1.24.0,<2.0` (`1.28.2` instalado; evita `onnxruntime`/`networkx` trazidos pelo `PyMuPDF 2.2`, mantendo o futuro `.exe` enxuto) usando `import pymupdf` com normalização `NFKC` para ligaduras tipográficas (`ﬁ`/`ﬂ`) e parada antecipada em `max_pages`.
- **Parsing acadêmico:** `ArticleRecord` imutável (`ano: int | None`), `STOPWORDS` `frozenset` normalizado (172 termos únicos PT/EN), rótulos de palavras-chave ancorados no início da linha (`^`) com proteção de siglas com ponto (`U.S.A.`, `Ph.D.`), validação de metadados sujos de título e autor (`samsung`, `Windows User`, `Microsoft Word`).
- **Geração de PDFs sintéticos em testes:** `page.insert_htmlbox(rect, html)` + `html.escape` + `\n → <br>` em `tests/conftest.py` (`make_academic_pdf`) preservando 100% Unicode (`João`, `Mônica`, `•`, `–`, `—`) e tamanhos de fonte distintos.
- **Cache:** SQLite local (stdlib `sqlite3`) com invalidação por caminho + tamanho + `mtime`.
- **Legado:** 13 protótipos arquivados em `legacy/` e v1.4 em `legacy/v1.4/`; `*:Zone.Identifier` removidos; `assets/mascote.png` normalizado (PNG 1024×1024).
- **Entrega:** Desenvolvimento e testes TDD em Linux; distribuição final em `.exe` Windows via PyInstaller.
- **TDD Estrito:** Toda feature ou bugfix segue `Red → Green → Refactor`.

## Pendências / Bloqueios Conhecidos

- **Pré-requisito de sistema para a Fase 5 (GUI no Linux):** `python3-tk` (`tkinter`) não está instalado no host Linux atual (`sudo apt install python3-tk` será necessário antes de rodar a GUI localmente na Fase 5; não bloqueia as Fases 3–4 headless).

## Próxima Ação

Executar `/gsd-plan-phase 3` para planejar a **Fase 3: Escala, Subpastas e Cache Local (SQLite)** (`PERF-01..04`).
