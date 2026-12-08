# Requisitos — Agente Arquivista v2.0

**Definido em:** 2026-12-08  
**Valor Central:** Catalogar, pesquisar e analisar bibliotecas locais de artigos acadêmicos em PDF com precisão, velocidade e visual moderno, 100% offline.

---

## Requisitos v2.0

### 1. Fundação e Higiene do Repositório (`REPO`)

- [x] **REPO-01**: Mover os 13 scripts históricos e protótipos para `legacy/` e remover todos os arquivos residuais `*:Zone.Identifier` do diretório de trabalho.
- [x] **REPO-02**: Estruturar o código ativo em pacote modular `src/arquivista/` (separando extração, cache, busca/análise, interface e empacotamento) e testes em `tests/`.
- [x] **REPO-03**: Criar `requirements.txt` (e `requirements-dev.txt` ou `pyproject.toml`) com versões fixadas/compatíveis para Python 3.12 (`pymupdf`, `pandas`, `Pillow`, `matplotlib`, `seaborn`, `customtkinter`, `pytest`).
- [x] **REPO-04**: Configurar ambiente de testes `pytest` executável de forma determinística (incluindo fixtures geradoras de PDFs sintéticos via `pymupdf`, sem depender do acervo privado de 408 PDFs).

### 2. Motor de Extração de PDFs (`EXTR`)

- [x] **EXTR-01**: Migrar de `fitz` para `import pymupdf`, removendo `time.sleep(0.05)` e os 2.472 registros duplicados/não utilizados de `PALAVRAS_CHAVE_IGNORAR`, substituindo por um conjunto (`frozenset`) limpo e único de stopwords PT/EN realmente aplicado.
- [x] **EXTR-02**: Extrair **título** com heurística baseada em layout/tamanho de fonte da 1ª página e filtragem de metadados inválidos (ex.: ignorar `"Microsoft Word"`, `"Untitled"`, nomes de arquivo `.docx`/`.pdf` e cabeçalhos/ISSN).
- [x] **EXTR-03**: Extrair **autores** com suporte completo a caracteres Unicode/acentos (ex.: `João`, `Mônica`, `André`, `César`), evitando capturar títulos, universidades ou departamentos como autores.
- [x] **EXTR-04**: Extrair **ano de publicação** priorizando padrões de publicação/metadado (`creationDate`/cabeçalho/rodapé) dentro de intervalo válido (`1900 <= ano <= ano_atual + 1`), armazenado como inteiro anulável (`int | None`, nunca exibindo `2023.0` ou `nan`).
- [x] **EXTR-05**: Extrair **palavras-chave** com suporte a múltiplas linhas (até o fim do bloco ou início da próxima seção como `Abstract`/`Introdução`), separadores `,`/`;`/`•`/`–` (sem quebrar siglas com ponto) e filtragem pelas stopwords limpas.
- [x] **EXTR-06**: Extrair **resumo/abstract** (quando presente nas primeiras páginas) para exibição no painel de detalhes, lendo no máximo as primeiras páginas relevantes (sem parsear o documento inteiro à toa quando já encontrado).

### 3. Escala, Subpastas e Cache Local (`PERF`)

- [x] **PERF-01**: Descobrir PDFs **recursivamente em subpastas** da pasta selecionada, preservando caminho relativo para exibição e caminho completo para abertura confiável do arquivo.
- [x] **PERF-02**: Implementar **cache local em SQLite** indexado por caminho + tamanho + `mtime`, reaproveitando metadados já extraídos de PDFs inalterados e reprocessando automaticamente arquivos novos ou modificados.
- [x] **PERF-03**: Permitir forçar reprocessamento (limpar/ignorar cache) quando o usuário desejar reextrair tudo.
- [x] **PERF-04**: Manter processamento assíncrono em thread com reporte preciso de progresso (quantos vieram do cache vs. lidos do disco), tratamento resiliente de PDFs corrompidos/protegidos e suporte a **cancelamento gracioso**.

### 4. Busca, Filtros e Análises do Archie (`SRCH` & `ANLZ`)

- [x] **SRCH-01**: Garantir busca literal segura (`regex=False`) nos filtros de título, autor e palavra-chave, sem erros ao digitar caracteres como `(`, `)`, `[`, `+`, `*`.
- [x] **SRCH-02**: Tornar todos os filtros textuais **insensíveis a maiúsculas e acentos** (`educacao` encontra `Educação`, `joao` encontra `João`).
- [x] **SRCH-03**: Suportar filtro de **ano** com validação amigável aceitando ano exato (`2023`) ou intervalo (`2020-2024`), sem falhar com entradas vazias ou inválidas.
- [x] **SRCH-04**: Persistir a ordenação escolhida na tabela no DataFrame filtrado, garantindo que a **exportação CSV** (`utf-8-sig`) respeite tanto os filtros quanto a ordenação ativa e inclua resumo/subpasta/palavras-chave formatadas.
- [x] **SRCH-05**: Abrir o PDF selecionado de forma **não bloqueante** (`os.startfile` no Windows, `subprocess.Popen` em Linux/macOS) usando o caminho real (incluindo subpastas).
- [x] **ANLZ-01**: Resgatar **contagem de frequência de termos** normalizada (sem acentos, case-insensitive, com remoção de stopwords).
- [x] **ANLZ-02**: Resgatar **análise de co-ocorrência de palavras-chave** (Top pares de temas que aparecem juntos nos artigos).
- [x] **ANLZ-03**: Resgatar **sugestão de temas e lacunas de pesquisa do Archie** (combinações de termos frequentes com baixa co-ocorrência + temas emergentes/únicos), separada da UI para ser 100% testável.

### 5. Nova Interface Desktop em CustomTkinter (`UI`)

- [x] **UI-01**: Construir interface moderna em **CustomTkinter** com paleta inspirada no tema Archie (tons quentes/terrosos com alto contraste WCAG para leitura confortável) e suporte consistente de estilos (corrigindo `Header.TFrame` e textos de status).
- [x] **UI-02**: Exibir cabeçalho com o mascote **Archie** (carregando `assets/mascote.png` via helper compatível com `sys._MEIPASS`, com fallback visual limpo caso a imagem não esteja presente).
- [x] **UI-03**: Implementar **filtros em tempo real** (com debounce curto) na área de busca, sem sobrescrever incorretamente mensagens de status ao trocar de pasta.
- [x] **UI-04**: Exibir tabela de resultados com colunas formatadas (ano sem `.0`/`nan`, indicação visual de ordenação) + **painel lateral/inferior de detalhes do artigo selecionado** (título completo, autores, ano, palavras-chave, resumo/abstract e botão/duplo-clique para abrir PDF).
- [x] **UI-05**: Reformular aba de **Visualização Gráfica** (Top Autores, Top Anos, Top Palavras-Chave) com alto contraste nos rótulos, truncamento inteligente de textos longos, layout sem sobreposição e atualização reativa aos filtros.
- [x] **UI-06**: Adicionar aba/painel **Insights do Archie** exibindo co-ocorrência de palavras-chave e sugestões de temas de pesquisa, além de garantir encerramento limpo da aplicação (`plt.close`, cancelamento de `after` e thread).

### 6. Empacotamento e Distribuição (`DIST`)

- [x] **DIST-01**: Centralizar resolução de recursos empacotados (`sys._MEIPASS`) incluindo `assets/mascote.png` e temas do CustomTkinter.
- [x] **DIST-02**: Criar arquivo `Arquivista.spec` reproduzível e script de build documentado para gerar `Arquivista.exe` no Windows (incluindo coleta de dados do `customtkinter` e `assets/`).
- [x] **DIST-03**: Adicionar workflow opcional de GitHub Actions (`windows-latest`) para gerar `Arquivista.exe` automaticamente a partir do repositório Linux.
- [x] **DIST-04**: Atualizar [Leia_me_Instruções.txt](file:///home/mads/Agente_Arquivista_teste/Leia_me_Instruções.txt) (e `README.md`) refletindo todos os recursos da v2.0 (subpastas, cache, filtros sem acentos/intervalo, painel de detalhes e Insights do Archie).

---

## Rastreabilidade (Requisitos → Fases)

| Requisito | Fase | Status |
|-----------|------|--------|
| REPO-01, REPO-02, REPO-03, REPO-04 | Fase 1 | Concluída |
| EXTR-01, EXTR-02, EXTR-03, EXTR-04, EXTR-05, EXTR-06 | Fase 2 | Concluída |
| PERF-01, PERF-02, PERF-03, PERF-04 | Fase 3 | Concluída |
| SRCH-01, SRCH-02, SRCH-03, SRCH-04, SRCH-05, ANLZ-01, ANLZ-02, ANLZ-03 | Fase 4 | Concluída |
| UI-01, UI-02, UI-03, UI-04, UI-05, UI-06 | Fase 5 | Concluída |
| DIST-01, DIST-02, DIST-03, DIST-04 | Fase 6 | Concluída |

**Cobertura:** 32 requisitos mapeados em 6 fases (100%).
