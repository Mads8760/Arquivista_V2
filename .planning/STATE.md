# Project State — Agente Arquivista v2.0

## Posição Atual

- **Milestone:** v2.0
- **Fase atual:** Fase 1 — Fundação, Higiene do Repositório e Ambiente TDD
- **Plano atual:** `01-01-PLAN.md` e `01-02-PLAN.md` (aprovados pelo verificador)
- **Status:** Fase 1 planejada e verificada (pronta para execução)
- **Última atividade:** 2026-12-08 — Planejamento e verificação goal-backward da Fase 1 concluídos (`PASS`).

Progresso geral: `[░░░░░░░░░░] 0% (0/6 fases)`

## Decisões Registradas

- **UI v2.0:** CustomTkinter (desktop Python offline, empacotável em `.exe`).
- **Motor PDF:** PyMuPDF (`import pymupdf`, substituindo `fitz` depreciado).
- **Geração de PDFs sintéticos em testes:** `page.insert_htmlbox(rect, html)` + `html.escape` para preservar 100% dos caracteres Unicode (`João`, `Mônica`, `•`, `–`, `—`) e tamanhos de fonte distintos.
- **Cache:** SQLite local (stdlib `sqlite3`) com invalidação por caminho + tamanho + `mtime`.
- **Legado:** Mover 13 scripts históricos para `legacy/` e v1.4 (`scripty_gui_v1.4.py`, `pdf_processador.py`) para `legacy/v1.4/`, remover `*:Zone.Identifier`, ignorar `build/` e `dist/` no `.gitignore`.
- **Entrega:** Desenvolvimento e testes TDD em Linux; distribuição final em `.exe` Windows via PyInstaller.
- **TDD Estrito:** Toda feature ou bugfix segue `Red → Green → Refactor`.

## Pendências / Bloqueios Conhecidos

- **Asset do mascote (resolvido):** `mascote.png_98e50365.jpg` (JPEG 1024×1024 RGB) presente na raiz — será convertido e organizado em `assets/mascote.png` no plano `01-01`.
- **Identidade Git (resolvido):** configurado localmente como `Mads8760 <madelu87@gmail.com>`.
- **Pré-requisito de sistema para a Fase 5 (GUI no Linux):** `python3-tk` (`tkinter`) não está instalado no host Linux atual (`sudo apt install python3-tk` será necessário antes de rodar a GUI localmente na Fase 5; não bloqueia as Fases 1–4 headless).
- **Ambiente Python:** `.venv` será criada e populada no plano `01-02`.

## Próxima Ação

Executar `/gsd-execute-phase 1` para executar os planos `01-01-PLAN.md` e `01-02-PLAN.md`.
