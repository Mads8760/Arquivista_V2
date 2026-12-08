# Agente Arquivista v2.0

Assistente desktop offline em Python (**CustomTkinter + PyMuPDF + SQLite + Matplotlib**) criado para catalogar, pesquisar, filtrar e analisar visualmente bibliotecas locais de artigos acadêmicos em PDF — acompanhado pelo mascote **Archie**.

## Principais Recursos (v2.0)

- **Extração robusta de PDFs (`PyMuPDF`):** título por análise de layout/fonte (ignorando cabeçalhos de revista e metadados sujos do Word), autores com suporte completo a Unicode/acentos, ano de publicação validado (`Int64` anulável sem `.0`/`nan`), palavras-chave multi-linha com proteção de siglas (`U.S.A.`, `Ph.D.`), normalização de ligaduras (`NFKC`) e extração de `Resumo`/`Abstract`.
- **Escala com subpastas e cache SQLite:** varredura recursiva de subpastas, cache local incremental (`~/.agente_arquivista/cache.sqlite3`) indexado por caminho + tamanho + `mtime_ns`, opção de forçar reprocessamento e worker assíncrono com cancelamento gracioso.
- **Busca, ordenação e exportação:** filtros literais (`regex=False`), insensíveis a acentos e maiúsculas em tempo real com debounce, filtro de ano exato (`2024`) ou intervalo (`2020-2024`), ordenação persistida na exportação CSV (`utf-8-sig` compatível com Excel) e abertura não bloqueante do PDF original.
- **Insights do Archie e gráficos acessíveis:** frequência documental de termos, co-ocorrência de palavras-chave, sugestões determinísticas de temas/lacunas de pesquisa e paleta quente com contraste WCAG AA (`>= 4.5:1`).

## Arquitetura do Repositório

```text
├── src/arquivista/          # Código de produção modular (v2.0)
│   ├── __main__.py          # Entrypoint `python -m arquivista`
│   ├── paths.py             # Resolução centralizada de recursos (dev e PyInstaller _MEIPASS)
│   ├── models.py            # Dataclass ArticleRecord
│   ├── stopwords.py         # Normalização Unicode e stopwords PT/EN (frozenset)
│   ├── parsing.py           # Validadores e parsers puros de texto acadêmico
│   ├── extractor.py         # Extrator de layout PyMuPDF com parada antecipada
│   ├── cache.py             # Cache local SQLite (ArticleCache)
│   ├── pipeline.py          # Descoberta recursiva, processamento incremental e LibraryWorker
│   ├── search.py            # Filtros literais sem acentos, ordenação e exportação CSV
│   ├── opener.py            # Abertura não bloqueante de PDFs (Windows/macOS/Linux)
│   ├── analytics.py         # Frequência documental, co-ocorrência e sugestões do Archie
│   └── ui/                  # Camada de apresentação (Humble View / MVP)
│       ├── theme.py         # Paleta WCAG AA e carregador seguro do mascote
│       ├── charts.py        # Gráficos OOP em Matplotlib
│       ├── presenter.py     # Estado e lógica de apresentação (LibraryPresenter)
│       ├── lifecycle.py     # DebounceScheduler, drenagem de fila e shutdown limpo
│       └── app.py           # Janela desktop CustomTkinter 6.0 (ArchivistWindow)
├── tests/                   # Suíte automatizada TDD (pytest)
├── assets/                  # Mascote Archie (`mascote.png` e `mascote.ico`)
├── scripts/
│   ├── run_arquivista.py    # Launcher top-level para PyInstaller
│   └── build_windows.ps1    # Script PowerShell para gerar `dist/Arquivista.exe`
├── .github/workflows/
│   └── build-windows.yml    # CI/CD GitHub Actions (`windows-latest`)
├── Arquivista.spec          # Especificação PyInstaller reproduzível
├── legacy/                  # Histórico preservado dos protótipos e v1.4
└── Leia_me_Instruções.txt   # Guia do usuário final (alunos e pesquisadores)
```

## Desenvolvimento e Testes (Linux / Windows)

Requer **Python 3.12+** (no Linux, para abrir a janela gráfica localmente, instale `sudo apt install python3-tk`).

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# Executar a suíte completa de testes (zero warnings)
pytest -v -W error

# Executar a interface desktop localmente
PYTHONPATH=src python -m arquivista
```

## Gerar o Executável Windows (`Arquivista.exe`)

### Opção 1 — Direto no Windows (PowerShell)

```powershell
.\scripts\build_windows.ps1
```

O script `scripts/build_windows.ps1` cria `.venv`, instala as dependências + PyInstaller, executa `pytest -v -W error` e gera `dist\Arquivista.exe` com os temas do CustomTkinter e o mascote Archie embutidos.

### Opção 2 — Automático via GitHub Actions (a partir do Linux)

O workflow `.github/workflows/build-windows.yml` roda em `windows-latest` a cada Pull Request, tag `v*` ou disparo manual (*Actions → Build Windows Executable → Run workflow*), executando os testes no Windows (incluindo o smoke test da janela CustomTkinter) e disponibilizando o artefato **`Arquivista-Windows-v2.0`** contendo `Arquivista.exe` e `Leia_me_Instruções.txt`.
