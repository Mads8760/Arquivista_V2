# Roadmap — Agente Arquivista v2.0

## Visão Geral

Transformação incremental do Agente Arquivista da v1.4 para a v2.0 em **6 fases** guiadas por TDD estrito (`Red → Green → Refactor`), começando pela organização do repositório e reconstrução do núcleo testável (extração, cache, busca e análises) antes de construir a nova interface em CustomTkinter e o empacotamento final em `.exe` Windows.

## Fases

- [x] **Fase 1: Fundação, Higiene do Repositório e Ambiente TDD** — Limpar legado/lixo do Windows, estruturar `src/arquivista/` + `tests/` + `legacy/` e configurar `.venv` + `pytest`.
- [x] **Fase 2: Motor de Extração de PDFs Robusto** — Reconstruir a extração com `pymupdf` (título por layout, autores com acentos, ano validado, palavras-chave multi-linha + stopwords reais, resumo/abstract).
- [x] **Fase 3: Escala, Subpastas e Cache Local (SQLite)** — Suporte recursivo a subpastas, cache incremental SQLite por caminho/tamanho/`mtime` e execução assíncrona cancelável.
- [x] **Fase 4: Motor de Busca, Filtros e Análises do Archie** — Filtros literais e sem acentos, intervalo de anos, ordenação/CSV sincronizados, co-ocorrência de termos e sugestão de temas.
- [x] **Fase 5: Nova Interface Desktop (CustomTkinter) e Visualizações** — Construir UI moderna, filtros em tempo real, painel de detalhes/resumo, gráficos de alto contraste e aba Insights do Archie.
- [x] **Fase 6: Empacotamento Windows (`.exe`), Mascote e Release v2.0** — Configurar `sys._MEIPASS`, `Arquivista.spec`, pipeline de build Windows e documentação atualizada.

---

## Detalhamento das Fases

### Fase 1: Fundação, Higiene do Repositório e Ambiente TDD
**Objetivo:** Deixar o repositório limpo, versionado e pronto para desenvolvimento TDD em Linux.  
**Depende de:** Nada (fase inicial)  
**Requisitos:** `REPO-01`, `REPO-02`, `REPO-03`, `REPO-04`  
**Critérios de Sucesso:**
1. Todos os 13 scripts antigos estão organizados em `legacy/` e nenhum arquivo `*:Zone.Identifier` existe no workspace.
2. Estrutura `src/arquivista/` e `tests/` criada com `requirements.txt` / `pyproject.toml` e `.venv` funcional.
3. `pytest` executa com sucesso um teste smoke inicial + fixture geradora de PDF sintético via `pymupdf`.
4. `git status` limpo (sem `build/`, `dist/` ou artefatos temporários rastreados).

### Fase 2: Motor de Extração de PDFs Robusto
**Objetivo:** Garantir extração precisa e rápida de metadados acadêmicos em português e inglês, eliminando código morto e gargalos da v1.4.  
**Depende de:** Fase 1  
**Requisitos:** `EXTR-01`, `EXTR-02`, `EXTR-03`, `EXTR-04`, `EXTR-05`, `EXTR-06`  
**Critérios de Sucesso:**
1. `import pymupdf` usado sem warnings de depreciação e sem `time.sleep` artificial.
2. Stopwords armazenadas em conjunto único (`frozenset`) sem duplicatas e efetivamente aplicadas na extração de palavras-chave.
3. Testes automatizados validam extração correta de títulos com cabeçalho de revista/metadado sujo, autores com acentos (`João`, `Mônica`, `André`), anos válidos (`int | None`), palavras-chave em múltiplas linhas e resumo/abstract.
4. PDFs com erro/corrompidos retornam erro estruturado sem interromper o lote.

### Fase 3: Escala, Subpastas e Cache Local (SQLite)
**Objetivo:** Tornar o processamento de 400+ artigos instantâneo nas reaberturas e compatível com bibliotecas organizadas em subpastas.  
**Depende de:** Fase 2  
**Requisitos:** `PERF-01`, `PERF-02`, `PERF-03`, `PERF-04`  
**Critérios de Sucesso:**
1. Pastas com subpastas aninhadas têm todos os PDFs descobertos com caminho relativo e absoluto corretos.
2. Reprocessar uma pasta inalterada lê os metadados do cache SQLite sem reabrir os PDFs; alterar ou adicionar um PDF reprocessa apenas o arquivo alterado.
3. Opção de forçar reprocessamento ignora o cache e atualiza a base SQLite.
4. Worker assíncrono emite eventos de progresso consistentes e respeita sinal de cancelamento (`threading.Event`).

### Fase 4: Motor de Busca, Filtros e Análises do Archie
**Objetivo:** Entregar camada de consulta, exportação e inteligência analítica 100% desacoplada da GUI e coberta por testes.  
**Depende de:** Fase 3  
**Requisitos:** `SRCH-01`, `SRCH-02`, `SRCH-03`, `SRCH-04`, `SRCH-05`, `ANLZ-01`, `ANLZ-02`, `ANLZ-03`  
**Critérios de Sucesso:**
1. Buscas por título/autor/palavra-chave aceitam caracteres especiais (`(`, `[`, `+`) sem erro e ignoram acentos/maiúsculas.
2. Filtro de ano aceita ano exato (`2023`) e intervalo (`2020-2024`), retornando erro de validação amigável em entradas inválidas.
3. Ordenação por coluna (incluindo `ano` numérico com nulos no fim) persiste no conjunto filtrado e reflete fielmente no CSV exportado (`utf-8-sig`).
4. Serviço de abertura de arquivo usa estratégia não bloqueante (`os.startfile` / `Popen`) com caminho completo validado.
5. Módulo analítico calcula Top termos, Top pares co-ocorrentes e sugestões de temas/lacunas de pesquisa com resultados determinísticos testados.

### Fase 5: Nova Interface Desktop (CustomTkinter) e Visualizações
**Objetivo:** Entregar a nova experiência visual do Agente Arquivista em CustomTkinter com alto contraste, detalhes de artigo e Insights do Archie.  
**Depende de:** Fase 4  
**Requisitos:** `UI-01`, `UI-02`, `UI-03`, `UI-04`, `UI-05`, `UI-06`  
**Critérios de Sucesso:**
1. App abre com layout CustomTkinter responsivo, paleta Archie legível e carregamento seguro do mascote (com fallback elegante se `assets/mascote.png` não estiver presente).
2. Seleção de pasta, processamento com progresso/cancelamento e status funcionam sem sobrescritas incorretas.
3. Filtros em tempo real (com debounce) atualizam tabela, gráficos e insights; clicar em uma linha mostra resumo/metadados completos no painel de detalhes e duplo-clique abre o PDF.
4. Gráficos (Top Autores, Top Anos, Top Palavras-Chave) exibem rótulos legíveis, sem corte/sobreposição.
5. Fechar a janela encerra `after`, threads e `plt.close` sem deixar processo zumbi.

### Fase 6: Empacotamento Windows (`.exe`), Mascote e Release v2.0
**Objetivo:** Garantir build reproduzível do executável Windows com todos os recursos embutidos e documentação atualizada para alunos e pesquisadores.  
**Depende de:** Fase 5  
**Requisitos:** `DIST-01`, `DIST-02`, `DIST-03`, `DIST-04`  
**Critérios de Sucesso:**
1. Helper de caminhos resolve recursos corretamente tanto em desenvolvimento quanto em bundle PyInstaller (`sys._MEIPASS`).
2. `Arquivista.spec` + script/workflow GitHub Actions (`windows-latest`) geram `Arquivista.exe` com `customtkinter` e `assets/mascote.png` embutidos.
3. [Leia_me_Instruções.txt](file:///home/mads/Agente_Arquivista_teste/Leia_me_Instruções.txt) e `README.md` atualizados com instruções completas da v2.0.

---

## Progresso

| Fase | Status | Requisitos | Progresso |
|------|--------|------------|-----------|
| 1. Fundação, Higiene e TDD | Concluída (2/2 planos) | 4 | 100% |
| 2. Motor de Extração de PDFs | Concluída (2/2 planos) | 6 | 100% |
| 3. Escala, Subpastas e Cache | Concluída (2/2 planos) | 4 | 100% |
| 4. Busca, Filtros e Análises | Concluída (2/2 planos) | 8 | 100% |
| 5. Interface CustomTkinter e Gráficos | Concluída (2/2 planos) | 6 | 100% |
| 6. Empacotamento Windows e Release | Concluída (2/2 planos) | 4 | 100% |
