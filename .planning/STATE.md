# Project State — Agente Arquivista v2.0

## Posição Atual

- **Milestone:** v2.0
- **Fase atual:** Fase 1 concluída (`PASSED`) — pronto para planejar Fase 2
- **Plano atual:** —
- **Status:** Fase 1 concluída e verificada (`01-VERIFICATION.md`: `PASSED`)
- **Última atividade:** 2026-12-08 — Execução e verificação independente da Fase 1 (`fa842d1`, `39b33a3`, 5/5 testes passando sem warnings).

Progresso geral: `[██░░░░░░░░] 17% (1/6 fases)`

## Decisões Registradas

- **UI v2.0:** CustomTkinter (`6.0.0` instalado na `.venv`; desktop Python offline, empacotável em `.exe`).
- **Motor PDF:** PyMuPDF fixado em `>=1.24.0,<2.0` (`1.28.2` instalado; evita `onnxruntime`/`networkx` trazidos pelo `PyMuPDF 2.2`, mantendo o futuro `.exe` enxuto) usando `import pymupdf`.
- **Geração de PDFs sintéticos em testes:** `page.insert_htmlbox(rect, html)` + `html.escape` em `tests/conftest.py` (`make_academic_pdf`) preservando 100% Unicode (`João`, `Mônica`, `•`, `–`, `—`) e tamanhos de fonte distintos.
- **Cache:** SQLite local (stdlib `sqlite3`) com invalidação por caminho + tamanho + `mtime`.
- **Legado:** 13 protótipos arquivados em `legacy/` e v1.4 em `legacy/v1.4/`; `*:Zone.Identifier` removidos; `assets/mascote.png` normalizado (PNG 1024×1024).
- **Entrega:** Desenvolvimento e testes TDD em Linux; distribuição final em `.exe` Windows via PyInstaller.
- **TDD Estrito:** Toda feature ou bugfix segue `Red → Green → Refactor`.

## Pendências / Bloqueios Conhecidos

- **Pré-requisito de sistema para a Fase 5 (GUI no Linux):** `python3-tk` (`tkinter`) não está instalado no host Linux atual (`sudo apt install python3-tk` será necessário antes de rodar a GUI localmente na Fase 5; não bloqueia as Fases 2–4 headless).

## Próxima Ação

Executar `/gsd-plan-phase 2` para planejar a **Fase 2: Motor de Extração de PDFs Robusto** (`EXTR-01..06`).
