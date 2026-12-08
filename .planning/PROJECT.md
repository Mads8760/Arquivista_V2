# Agente Arquivista v2.0

## O Que É Este Projeto

O **Agente Arquivista** (com seu mascote **Archie**) é um assistente desktop offline de pesquisa acadêmica em Python, criado para ajudar alunos e pesquisadores a catalogar, explorar, filtrar e analisar visualmente bibliotecas locais com centenas de artigos em PDF (como o acervo inicial de 408 artigos da disciplina).

## Valor Central

Transformar qualquer pasta (e subpastas) de artigos acadêmicos em PDF em uma biblioteca local pesquisável, confiável e visualmente intuitiva — com extração precisa de metadados, filtros instantâneos, análises de tendências/temas e abertura direta do PDF original, 100% offline e acessível via executável standalone no Windows.

## Contexto Atual (Evolução da v1.4 → v2.0)

O projeto nasceu de forma iterativa através de 15 scripts Python (de protótipos CLI com `pypdf` até a v1.4 com Tkinter + PyMuPDF + Seaborn empacotada em `dist/Arquivista.exe`). A auditoria técnica da v1.4 ([scripty_gui_v1.4.py](file:///home/mads/Agente_Arquivista_teste/scripty_gui_v1.4.py) e [pdf_processador.py](file:///home/mads/Agente_Arquivista_teste/pdf_processador.py)) revelou uma base funcional promissora, porém com dívidas críticas que motivam a v2.0:

- **Qualidade de código e performance:** 2.472 linhas de código morto/repetido em `PALAVRAS_CHAVE_IGNORAR`, atraso artificial (`time.sleep(0.05)` ≈ 20s extras em 408 PDFs) e leitura de todas as páginas de cada PDF apenas para buscar palavras-chave.
- **Extração de metadados frágil:** regex de autores ignora nomes com acentos (`João`, `André`), títulos pegam cabeçalhos/lixo de metadados do Word, anos capturam datas históricas arbitrárias e palavras-chave perdem quebras de linha.
- **Bugs de interface e filtros:** `str.contains` com `regex=True` quebra em caracteres especiais (`(`, `[`, `+`), coluna `ano` exibe `2023.0`/`nan`, status de pasta selecionada é sobrescrito, contraste ilegível nos gráficos (`#fafafa` em fundo bege) e falta `plt.close()` ao encerrar.
- **Funcionalidades perdidas no caminho:** recursos valiosos de [scripty_gui_desenvolvida.py](file:///home/mads/Agente_Arquivista_teste/scripty_gui_desenvolvida.py) — busca insensível a acentos, análise de co-ocorrência de palavras-chave e sugestão de temas de pesquisa — não migraram para a v1.4.
- **Higiene e engenharia:** falta controle de versão organizado, `requirements.txt`, testes automatizados e o asset `assets/mascote.png` no repositório.

## Requisitos de Alto Nível

### Validados (já funcionavam na v1.4 e devem ser preservados/melhorados)
- [x] Seleção de pasta de PDFs com processamento assíncrono (`threading` + `queue`) e barra de progresso
- [x] Tabela de resultados ordenável por coluna com abertura do PDF original por duplo-clique
- [x] Visualização gráfica dos principais autores, anos e palavras-chave
- [x] Exportação dos resultados filtrados para CSV compatível com Excel (`utf-8-sig`)

### Ativos (Escopo v2.0)
- [ ] Reorganização do repositório (`src/`, `tests/`, `legacy/`, remoção de `:Zone.Identifier`, `.gitignore`, `requirements.txt`, TDD)
- [ ] Extração robusta de metadados de PDFs (título limpo, autores Unicode/acentos, ano validado, resumo/abstract, palavras-chave multi-linha + stopwords reais e aplicáveis, `import pymupdf`)
- [ ] Leitura recursiva de subpastas e cache local em SQLite (evitar reprocessamento de PDFs inalterados)
- [ ] Filtros robustos em tempo real (`regex=False`, busca insensível a acentos, ano exato/intervalo sem `float64`/`nan`, ordenação refletida no CSV)
- [ ] Análises avançadas do Archie (co-ocorrência de palavras-chave e sugestão de temas/lacunas de pesquisa)
- [ ] Nova interface desktop em **CustomTkinter** com alto contraste, painel de detalhes/resumo do artigo selecionado e gráficos legíveis
- [ ] Empacotamento reproduzível em `.exe` Windows (PyInstaller com `sys._MEIPASS` e `assets/mascote.png` embutido)

### Fora de Escopo (v2.0)
- OCR para PDFs puramente escaneados (imagem sem camada de texto) — complexidade alta de binários externos (Tesseract) no `.exe`; reavaliar na v3.0
- Integração com APIs externas/LLMs na nuvem — o app deve permanecer 100% offline e gratuito para alunos
- Sincronização multi-usuário ou servidor web remoto

## Decisões-Chave

| Decisão | Justificativa | Status |
|---------|---------------|--------|
| Interface desktop em **CustomTkinter** | Visual moderno e limpo, mantém operação 100% offline e empacotamento em `.exe` único para Windows | Aprovada |
| Motor PDF via **PyMuPDF (`import pymupdf`)** | Substitui a API depreciada `fitz`, mantém alta velocidade e precisão na leitura de blocos/fontes | Aprovada |
| Cache local em **SQLite** (stdlib `sqlite3`) | Zero dependências extras, invalidação por caminho + tamanho + `mtime`, acelera reabertura de acervos de 408+ PDFs | Aprovada |
| Legado preservado em `legacy/` | Mantém referência histórica dos 13 scripts anteriores sem poluir o código ativo em `src/` | Aprovada |
| Desenvolvimento/testes em Linux, entrega em `.exe` Windows | Ambiente atual de desenvolvimento é Linux; build Windows via PyInstaller `.spec` (Windows local ou GitHub Actions runner) | Aprovada |
| **TDD Estrito (`Red → Green → Refactor`)** | Regra global do projeto: toda funcionalidade ou correção começa por teste automatizado falhando | Obrigatória |

## Restrições e Dependências Abertas

- **Asset do mascote:** arquivo original localizado na raiz ([mascote.png_98e50365.jpg](file:///home/mads/Agente_Arquivista_teste/mascote.png_98e50365.jpg), JPEG 1024×1024 RGB); será normalizado para `assets/mascote.png` na Fase 1 (e usado para gerar ícone `.ico` na Fase 6), mantendo fallback visual seguro no código.
- **Empacotamento Windows (`.exe`):** PyInstaller não faz cross-compile nativo de Linux para Windows; na Fase 6 entregaremos o `.spec` reproduzível + workflow de build (GitHub Actions `windows-latest` e/ou script de build para rodar no Windows).
- **Dependências Python locais:** criar `.venv` na Fase 1 com `pymupdf`, `pandas`, `Pillow`, `matplotlib`, `seaborn`, `customtkinter`, `pytest`.

---
*Última atualização: 2026-12-08 após inicialização do projeto v2.0*
