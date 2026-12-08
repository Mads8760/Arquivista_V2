# Project State — Agente Arquivista v2.0

## Posição Atual

- **Milestone:** v2.0 — **CONCLUÍDO**
- **Fase atual:** Todas as 6 fases concluídas e verificadas (`PASSED`)
- **Plano atual:** —
- **Status:** Milestone **Agente Arquivista v2.0** 100% implementado e verificado (`06-VERIFICATION.md`: `PASSED`, 32/32 requisitos)
- **Última atividade:** 2026-12-08 — Execução, correção do isolamento `tkinter` em coleta (`11fbc22`) e verificação independente da Fase 6 (`b75e965`, `68ac467`, `11fbc22`, 96 passed / 1 skipped sem warnings).

Progresso geral: `[██████████] 100% (6/6 fases)`

## Decisões Registradas

- **UI v2.0:** CustomTkinter (`6.0.0` instalado na `.venv`; desktop Python offline, empacotável em `.exe`).
- **Motor PDF:** PyMuPDF fixado em `>=1.24.0,<2.0` (`1.28.2` instalado; evita `onnxruntime`/`networkx` trazidos pelo `PyMuPDF 2.2`, mantendo o futuro `.exe` enxuto) usando `import pymupdf` com normalização `NFKC` para ligaduras tipográficas (`ﬁ`/`ﬂ`) e parada antecipada em `max_pages`.
- **Parsing acadêmico:** `ArticleRecord` imutável (`ano: int | None`), `STOPWORDS` `frozenset` normalizado (172 termos únicos PT/EN), rótulos de palavras-chave ancorados no início da linha (`^`) com proteção de siglas com ponto (`U.S.A.`, `Ph.D.`), validação de metadados sujos de título e autor (`samsung`, `Windows User`, `Microsoft Word`).
- **Geração de PDFs sintéticos em testes:** `page.insert_htmlbox(rect, html)` + `html.escape` + `\n → <br>` em `tests/conftest.py` (`make_academic_pdf`) preservando 100% Unicode (`João`, `Mônica`, `•`, `–`, `—`) e tamanhos de fonte distintos.
- **Cache & Pipeline:** `ArticleCache` em SQLite (stdlib `sqlite3`, indexado por `caminho_completo + size + mtime_ns`, ignorando registros com erro, preservando outras pastas em `force_reprocess=True`) + `discover_pdfs` recursivo + `LibraryWorker` thread-safe com `ExitStack` e cancelamento determinístico via `threading.Event` (instância one-shot na UI da Fase 5).
- **Legado:** 13 protótipos arquivados em `legacy/` e v1.4 em `legacy/v1.4/`; `*:Zone.Identifier` removidos; `assets/mascote.png` normalizado (PNG 1024×1024).
- **Busca, CSV e Análises:** `search.py` (filtros literais `regex=False` sem acentos, `ano` em `Int64`, ordenação preservando `pd.NA`, máscara explícita `dtype=bool` em `palavras_chave` para Pandas 3.1, CSV `utf-8-sig`), `opener.py` (`os.startfile`/`Popen` não bloqueante) e `analytics.py` (frequência documental, co-ocorrência sem auto-pares, sugestões balanceadas determinísticas sem *starvation*).
- **Interface Desktop (Humble View / MVP):** `theme.py` (14/14 pares WCAG AA `6.6:1`–`17.1:1`, mascote com fallback), `charts.py` (OOP `Figure` com layout `constrained` e `df["erro"].isna()`), `presenter.py`, `lifecycle.py` (cache em `Path.home()/.agente_arquivista`, `DebounceScheduler`, `drain_worker_queue`, `shutdown_app_resources`), `app.py` (CustomTkinter 6.0 sem `textvariable` nos filtros com placeholder e `identify_region` no duplo-clique) e `__main__.py`.
- **Empacotamento & Release v2.0:** `paths.py` centralizado (`is_frozen`, `get_mascote_path`, `get_icon_path`, `get_customtkinter_assets_dir` sem importar `tkinter`), `assets/mascote.ico` multi-resolução (16–256px), `scripts/run_arquivista.py`, `Arquivista.spec` (`collect_data_files('customtkinter')`, `upx=False`, sem excluir `unittest`), `scripts/build_windows.ps1`, `.github/workflows/build-windows.yml` (`windows-latest`, `shell: pwsh`), `Leia_me_Instruções.txt` v2.0 e `README.md`.
- **Entrega:** Desenvolvimento e testes TDD em Linux; distribuição final em `.exe` Windows via PyInstaller.
- **TDD Estrito:** Toda feature ou bugfix segue `Red → Green → Refactor`.

## Pendências / Bloqueios Conhecidos

- **Pré-requisito de sistema para a Fase 5 (GUI no Linux):** `python3-tk` (`tkinter`) não está instalado no host Linux atual (`sudo apt install python3-tk` será necessário antes de rodar a GUI localmente na Fase 5; não bloqueia as Fases 3–4 headless).

## Próxima Ação

- Para gerar o `Arquivista.exe` Windows automaticamente: subir o repositório ao GitHub e acionar o workflow `.github/workflows/build-windows.yml` (*Actions → Build Windows Executable*), ou executar `.\scripts\build_windows.ps1` em uma máquina Windows.
- Para auditar ou arquivar formalmente o milestone no GSD: `/gsd-audit-milestone` ou `/gsd-complete-milestone`.
