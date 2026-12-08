# Project State — Agente Arquivista v2.0

## Posição Atual

- **Milestone:** v2.0
- **Fase atual:** Nenhuma iniciada (pronto para planejar Fase 1)
- **Plano atual:** —
- **Status:** Projeto inicializado (`/gsd-new-project` concluído)
- **Última atividade:** 2026-12-08 — Criação de `PROJECT.md`, `REQUIREMENTS.md`, `ROADMAP.md`, `STATE.md`, `config.json` e inicialização do Git (`.gitignore`).

Progresso geral: `[░░░░░░░░░░] 0% (0/6 fases)`

## Decisões Registradas

- **UI v2.0:** CustomTkinter (desktop Python offline, empacotável em `.exe`).
- **Motor PDF:** PyMuPDF (`import pymupdf`, substituindo `fitz` depreciado).
- **Cache:** SQLite local (stdlib `sqlite3`) com invalidação por caminho + tamanho + `mtime`.
- **Legado:** Mover 13 scripts históricos para `legacy/`, remover `*:Zone.Identifier`, ignorar `build/` e `dist/` no `.gitignore`.
- **Entrega:** Desenvolvimento e testes TDD em Linux; distribuição final em `.exe` Windows via PyInstaller.
- **TDD Estrito:** Toda feature ou bugfix segue `Red → Green → Refactor`.

## Pendências / Bloqueios Conhecidos

- **Asset do mascote (resolvido):** `mascote.png_98e50365.jpg` (JPEG 1024×1024 RGB) presente na raiz — será convertido e organizado em `assets/mascote.png` na Fase 1.
- **Identidade Git (resolvido):** configurado localmente como `Mads8760 <madelu87@gmail.com>`.
- **Ambiente Python:** `pandas`, `matplotlib`, `seaborn`, `customtkinter` e `pytest` serão instalados em `.venv` na Fase 1.

## Próxima Ação

Executar `/gsd-plan-phase 1` para planejar a **Fase 1: Fundação, Higiene do Repositório e Ambiente TDD**.
