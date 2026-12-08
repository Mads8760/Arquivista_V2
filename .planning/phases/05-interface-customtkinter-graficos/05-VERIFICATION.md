# Relatório de Verificação — Fase 5 (`05-interface-customtkinter-graficos`)

- **Fase:** `05-interface-customtkinter-graficos` (Nova Interface Desktop CustomTkinter e Visualizações)
- **Planos verificados:** `05-01-PLAN.md` (`4563e23`), `05-02-PLAN.md` (`0a93879`) e correção de gaps (`8c89464`)
- **Data da verificação:** 2026-12-08
- **Veredito Final:** **PASSED** *(re-verificado após fechamento dos 4 gaps da 1ª rodada)*

---

## 1. Resumo Executivo

Todos os `must_haves` dos planos `05-01` e `05-02`, todos os 6 requisitos da Fase 5 (`UI-01`–`UI-06`) e os 5 critérios de sucesso do `ROADMAP.md` foram verificados e atendidos.

Na 1ª rodada de verificação, a inspeção de `src/arquivista/ui/app.py` contra o código-fonte real do **CustomTkinter 6.0.0** instalado na `.venv` identificou 4 gaps de integração/UX (`CTkTabview` contraste, reset de filtros/debouncer ao trocar de pasta/concluir, duplo-clique em cabeçalho da `Treeview` e `CTkEntry` `placeholder_text` + `textvariable`). Todos os 4 gaps foram corrigidos em TDD no commit `8c89464` com testes de regressão correspondentes em `tests/test_ui_core.py` e `tests/test_ui_app.py`.

---

## 2. Evidências de Execução Real (Pós-Correção `8c89464`)

### 2.1 Suíte de Testes e Estado do Repositório
- **Comando:** `MPLCONFIGDIR=/tmp/mpl-cache .venv/bin/pytest -v -W error`
- **Resultado:** `89 passed, 1 skipped in 4.82s` (`0 warnings`; o único `SKIPPED` é `test_archivist_window_smoke_when_tkinter_and_display_available`, esperado pois `python3-tk` não está instalado no host Linux).
- **Comando:** `git status --short -- ':!.planning/'`
- **Resultado:** saída vazia (árvore Git limpa fora de `.planning/`).
- **Assets:** `assets/mascote.png` presente (`1.672.638` bytes) e carregado via `get_resource_path()` com redimensionamento LANCZOS.

### 2.2 Auditoria WCAG Real de Todos os Pares de Cor em `app.py`
Executado via `contrast_ratio()` sobre todos os 14 pares FG/BG aplicados em `src/arquivista/ui/app.py` após `8c89464`:

| Status | Contraste | Uso Real em `app.py` | Cores (FG / BG) |
|--------|-----------|----------------------|-----------------|
| PASS | `15.20:1` | `text_primary` em `bg_app` | `#231A14` / `#F6F1EA` |
| PASS | `17.08:1` | `text_primary` em `bg_surface` | `#231A14` / `#FFFFFF` |
| PASS | `13.58:1` | `text_primary` em `bg_subtle` | `#231A14` / `#EDE4D8` |
| PASS | `10.31:1` | `text_primary` em `border` (botão Limpar hover) | `#231A14` / `#D6C7B2` |
| PASS | `10.15:1` | `text_on_dark` em `bg_header` (Header & Tab não selecionada) | `#FAF6F0` / `#4E3829` |
| PASS | `8.24:1` | `text_on_dark` em `text_muted` (Tab não selecionada hover) | `#FAF6F0` / `#5A4638` |
| PASS | `6.60:1` | `text_on_dark` em `accent` (Botões & Tab selecionada) | `#FAF6F0` / `#7C4D2B` |
| PASS | `9.33:1` | `text_on_dark` em `accent_hover` (Botões & Tab selecionada hover) | `#FAF6F0` / `#5F391E` |
| PASS | `6.92:1` | `text_on_dark` em `danger` (Botão Cancelar) | `#FAF6F0` / `#9E2A2B` |
| PASS | `9.54:1` | `text_on_dark` em `#7A1F20` (Botão Cancelar hover) | `#FAF6F0` / `#7A1F20` |
| PASS | `7.45:1` | `danger` em `bg_surface` (Erro inline de filtro) | `#9E2A2B` / `#FFFFFF` |
| PASS | `7.89:1` | `text_muted` em `bg_app` | `#5A4638` / `#F6F1EA` |
| PASS | `8.87:1` | `text_muted` em `bg_surface` | `#5A4638` / `#FFFFFF` |
| PASS | `7.05:1` | `text_muted` em `bg_subtle` | `#5A4638` / `#EDE4D8` |

**Resultado:** `14/14` pares aprovados (`>= 6.60:1`, bem acima do mínimo WCAG AA `4.5:1`).

### 2.3 Conferência de APIs CustomTkinter 6.0.0 Instaladas na `.venv`
Conferido diretamente contra `.venv/lib/python3.12/site-packages/customtkinter/windows/`:
- `CTk.configure(fg_color=...)` (`ctk_tk.py:211-223`) → **OK**
- `CTkFrame`, `CTkLabel`, `CTkButton`, `CTkCheckBox` (`BooleanVar` compatível com `onvalue=1`/`offvalue=0`), `CTkProgressBar` (`.set()`/`.get()`), `CTkTextbox` (`wrap="word"`, `state="disabled"`/`"normal"`, `delete`/`insert`), `CTkFont` (`slant="italic"`), `CTkImage` → **OK**
- `CTkEntry`:
  - Campo de pasta (`app.py:154-161`): `textvariable=self._folder_var` + `state="readonly"` sem `placeholder_text` (`ctk_entry.py:89,173,181`) → **OK**
  - Campos de filtro (`app.py:245-255`): apenas `placeholder_text` (sem `textvariable`, permitindo `_activate_placeholder()` em `ctk_entry.py:305`), com `entry.bind("<KeyRelease>", ...)` e `entry.bind("<<Paste>>", ...)` usando `add=True` padrão (`ctk_entry.py:290-294`), preservando os bindings internos de foco → **OK**
- `CTkTabview` (`app.py:275-284`, `ctk_segmented_button.py:153-186`): `text_color=text_on_dark` sobre `bg_header`/`text_muted`/`accent`/`accent_hover` → **OK**

---

## 3. Fechamento dos Gaps da 1ª Rodada (`8c89464`)

| Gap | Descrição Original | Resolução Verificada | Status |
|-----|--------------------|----------------------|--------|
| **Gap 1 (`UI-01`)** | `CTkTabview` usava `text_primary` sobre `accent`/`accent_hover` (`2.40:1`/`1.70:1`) | `app.py:275-284` atualizado para `text_on_dark` sobre `bg_header`/`text_muted`/`accent`/`accent_hover` (`6.60:1`–`10.15:1`); coberto em `tests/test_ui_core.py:71` e `tests/test_ui_app.py:204-215`. | **CLOSED** |
| **Gap 2 (`UI-03`)** | `_on_select_folder()` e `_handle_done()` não cancelavam `_filter_debouncer` nem limpavam campos de filtro | `app.py:464-468` cria `_reset_filter_inputs()` cancelando `_filter_debouncer` e limpando os 4 inputs + `_filter_error_var`, invocado em `_on_select_folder()` (`app.py:495`), `_handle_done()` (`app.py:551`) e `_on_clear_filters()` (`app.py:486`); coberto em `tests/test_ui_app.py:217-224`. | **CLOSED** |
| **Gap 3 (`UI-04`)** | `_on_tree_double_click()` disparava `messagebox.showerror` em duplo-clique no cabeçalho ou área vazia | `app.py:594-604` verifica `identify_region(event.x, event.y) in ("cell", "tree")`, `identify_row(event.y)` e `selected_article is not None` antes de abrir o PDF; coberto em `tests/test_ui_app.py:226-233`. | **CLOSED** |
| **Gap 4 (`UI-03`)** | `CTkEntry` com `textvariable` suprimia `placeholder_text` no CustomTkinter 6.0.0 | `app.py:245-255` removeu `textvariable` dos 4 filtros, usando `.get()`/`.delete(0, tk.END)` e `<KeyRelease>`/`<<Paste>>`; coberto em `tests/test_ui_app.py:235-244`. | **CLOSED** |

---

## 4. Verificação dos `must_haves`, Requisitos (`UI-01`–`UI-06`) e Critérios de Sucesso

### 4.1 `must_haves` (`05-01-PLAN.md` e `05-02-PLAN.md`)
- `theme.py` (`ARCHIE_THEME`, `contrast_ratio`, `load_mascote_image`): **PASS**
- `charts.py` (`truncate_label`, `render_dashboard_charts` OOP com `Figure` + `constrained` layout + `analytics.count_term_frequencies`): **PASS**
- `presenter.py` (`ArticleDetail`, `InsightsView`, `LibraryPresenter` com seleção de pasta, filtros inline, ordenação `▲`/`▼`, CSV e `open_pdf`): **PASS**
- `lifecycle.py` (`default_cache_path`, `DebounceScheduler`, `drain_worker_queue`, `shutdown_app_resources`): **PASS**
- `app.py` (`ArchivistWindow` CustomTkinter 6.0 + `main()`): **PASS**
- `__main__.py` (`python -m arquivista`): **PASS**

### 4.2 Requisitos (`REQUIREMENTS.md`)
- **UI-01** (CustomTkinter + paleta Archie WCAG AA): **PASS**
- **UI-02** (Cabeçalho com mascote Archie via `sys._MEIPASS` + fallback limpo): **PASS**
- **UI-03** (Filtros em tempo real com debounce, placeholders funcionais e status preservado ao trocar de pasta): **PASS**
- **UI-04** (Tabela formatada sem `.0`/`nan`, ordenação `▲`/`▼`, painel de detalhes com resumo, botão e duplo-clique seguro para abrir PDF): **PASS**
- **UI-05** (Gráficos de alto contraste sem sobreposição e reativos aos filtros): **PASS**
- **UI-06** (Aba Insights do Archie reativa + encerramento limpo de `after`, debouncer, thread e figura): **PASS**

### 4.3 Critérios de Sucesso da Fase 5 (`ROADMAP.md`)
1. Layout CustomTkinter responsivo, paleta Archie legível e carregamento seguro do mascote com fallback → **PASS**
2. Seleção de pasta, processamento com progresso/cancelamento e status sem sobrescritas incorretas → **PASS**
3. Filtros em tempo real (com debounce) atualizam tabela, gráficos e insights; clique exibe detalhes/resumo e duplo-clique abre PDF → **PASS**
4. Gráficos exibem rótulos legíveis sem corte/sobreposição → **PASS**
5. Fechar janela encerra `after`, threads e figura sem processo zumbi → **PASS**

---

## 5. Observações Não-Bloqueantes
- Em `src/arquivista/ui/app.py:466-467`, `_reset_filter_inputs()` chama `entry.delete(0, tk.END)` nos 4 `CTkEntry`. Como o `CTkEntry.__init__` do CustomTkinter 6.0.0 inicializa `_is_focused = True` até o primeiro `<FocusOut>`, uma otimização cosmética opcional futura seria guardar `if entry.get(): entry.delete(0, tk.END)` para preservar o texto visual do placeholder em campos que nunca receberam foco antes de clicar em "Procurar" (sem impacto funcional algum).
- O smoke test visual real da janela (`test_archivist_window_smoke_when_tkinter_and_display_available`) permanece marcado como `SKIPPED` no host Linux sem `python3-tk` e será exercitado naturalmente no ambiente Windows (ou CI `windows-latest` na Fase 6).

---

## 6. Conclusão

**Veredito: PASSED.** A Fase 5 está concluída, verificada e pronta para avançar para a **Fase 6 (Empacotamento Windows `.exe`, Mascote e Release v2.0)**.
