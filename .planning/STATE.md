# Project State — Agente Arquivista v2.0

## Posição Atual

- **Milestone:** v2.0
- **Fase atual:** Fase 5 — Nova Interface Desktop (CustomTkinter) e Visualizações (`UI-01..06`)
- **Plano atual:** `05-01-PLAN.md` e `05-02-PLAN.md` (aprovados pelo verificador)
- **Status:** Fase 5 planejada e verificada (`PASS`), pronta para execução
- **Última atividade:** 2026-12-08 — Planejamento e verificação goal-backward da Fase 5 concluídos (`PASS`).

Progresso geral: `[███████░░░] 67% (4/6 fases)`

## Decisões Registradas

- **UI v2.0:** CustomTkinter (`6.0.0` instalado na `.venv`; desktop Python offline, empacotável em `.exe`).
- **Motor PDF:** PyMuPDF fixado em `>=1.24.0,<2.0` (`1.28.2` instalado; evita `onnxruntime`/`networkx` trazidos pelo `PyMuPDF 2.2`, mantendo o futuro `.exe` enxuto) usando `import pymupdf` com normalização `NFKC` para ligaduras tipográficas (`ﬁ`/`ﬂ`) e parada antecipada em `max_pages`.
- **Parsing acadêmico:** `ArticleRecord` imutável (`ano: int | None`), `STOPWORDS` `frozenset` normalizado (172 termos únicos PT/EN), rótulos de palavras-chave ancorados no início da linha (`^`) com proteção de siglas com ponto (`U.S.A.`, `Ph.D.`), validação de metadados sujos de título e autor (`samsung`, `Windows User`, `Microsoft Word`).
- **Geração de PDFs sintéticos em testes:** `page.insert_htmlbox(rect, html)` + `html.escape` + `\n → <br>` em `tests/conftest.py` (`make_academic_pdf`) preservando 100% Unicode (`João`, `Mônica`, `•`, `–`, `—`) e tamanhos de fonte distintos.
- **Cache & Pipeline:** `ArticleCache` em SQLite (stdlib `sqlite3`, indexado por `caminho_completo + size + mtime_ns`, ignorando registros com erro, preservando outras pastas em `force_reprocess=True`) + `discover_pdfs` recursivo + `LibraryWorker` thread-safe com `ExitStack` e cancelamento determinístico via `threading.Event` (instância one-shot na UI da Fase 5).
- **Legado:** 13 protótipos arquivados em `legacy/` e v1.4 em `legacy/v1.4/`; `*:Zone.Identifier` removidos; `assets/mascote.png` normalizado (PNG 1024×1024).
- **Busca, CSV e Análises:** `search.py` (filtros literais `regex=False` sem acentos, `ano` em `Int64`, ordenação preservando `pd.NA`, máscara explícita `dtype=bool` em `palavras_chave` para Pandas 3.1, CSV `utf-8-sig`), `opener.py` (`os.startfile`/`Popen` não bloqueante) e `analytics.py` (frequência documental, co-ocorrência sem auto-pares, sugestões balanceadas determinísticas sem *starvation*).
- **Entrega:** Desenvolvimento e testes TDD em Linux; distribuição final em `.exe` Windows via PyInstaller.
- **TDD Estrito:** Toda feature ou bugfix segue `Red → Green → Refactor`.

## Pendências / Bloqueios Conhecidos

- **Pré-requisito de sistema para a Fase 5 (GUI no Linux):** `python3-tk` (`tkinter`) não está instalado no host Linux atual (`sudo apt install python3-tk` será necessário antes de rodar a GUI localmente na Fase 5; não bloqueia as Fases 3–4 headless).

## Próxima Ação

Executar `/gsd-execute-phase 5` para executar os planos `05-01-PLAN.md` e `05-02-PLAN.md` da Fase 5.
