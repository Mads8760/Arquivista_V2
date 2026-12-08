"""Headless TDD suite for Archie WCAG theme, Matplotlib charts, and LibraryPresenter."""

from __future__ import annotations

import ast
import io
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import pandas as pd
from PIL import Image
import pytest

from arquivista.models import ArticleRecord
from arquivista.pipeline import ProcessingResult
from arquivista.search import FilterCriteria, records_to_dataframe


def _sample_records() -> list[ArticleRecord]:
    return [
        ArticleRecord(
            arquivo="artigo_educacao.pdf",
            caminho_completo="/acervo/2020/artigo_educacao.pdf",
            titulo="Educação Superior e Bibliotecas Digitais",
            autor="João da Silva | Professor Doutor Com Nome Extremamente Longo Para Testar Truncamento",
            ano=2020,
            palavras_chave=("Educação", "Bibliotecas", "Pesquisa"),
            resumo="Estudo aprofundado sobre bibliotecas universitárias digitais.",
            erro=None,
            caminho_relativo="2020/artigo_educacao.pdf",
        ),
        ArticleRecord(
            arquivo="artigo_ia.pdf",
            caminho_completo="/acervo/2024/artigo_ia.pdf",
            titulo="Inteligência Artificial na Catalogação",
            autor="Mônica Andrade | João da Silva",
            ano=2024,
            palavras_chave=("Inteligência Artificial", "Educação"),
            resumo="Aplicação prática de IA na organização de acervos.",
            erro=None,
            caminho_relativo="2024/artigo_ia.pdf",
        ),
        ArticleRecord(
            arquivo="sem_ano.pdf",
            caminho_completo="/acervo/sem_ano.pdf",
            titulo="Catalogação sem Data",
            autor="Autor não encontrado",
            ano=None,
            palavras_chave=("Acessibilidade",),
            resumo="",
            erro=None,
            caminho_relativo="sem_ano.pdf",
        ),
    ]


def test_archie_theme_meets_wcag_aa_contrast() -> None:
    from arquivista.ui.theme import ARCHIE_THEME, contrast_ratio

    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0, rel=1e-2)

    pairs = [
        (ARCHIE_THEME.text_primary, ARCHIE_THEME.bg_app),
        (ARCHIE_THEME.text_primary, ARCHIE_THEME.bg_surface),
        (ARCHIE_THEME.text_primary, ARCHIE_THEME.bg_subtle),
        (ARCHIE_THEME.text_muted, ARCHIE_THEME.bg_app),
        (ARCHIE_THEME.text_muted, ARCHIE_THEME.bg_surface),
        (ARCHIE_THEME.text_muted, ARCHIE_THEME.bg_subtle),
        (ARCHIE_THEME.text_on_dark, ARCHIE_THEME.bg_header),
        (ARCHIE_THEME.text_on_dark, ARCHIE_THEME.text_muted),
        (ARCHIE_THEME.text_on_dark, ARCHIE_THEME.accent),
        (ARCHIE_THEME.text_on_dark, ARCHIE_THEME.accent_hover),
        (ARCHIE_THEME.text_on_dark, ARCHIE_THEME.danger),
    ]
    for fg, bg in pairs:
        assert contrast_ratio(fg, bg) >= 4.5, f"Low contrast for {fg} on {bg}"


def test_load_mascote_image_loads_resized_png_and_falls_back_cleanly(tmp_path: Path) -> None:
    from arquivista.ui.theme import load_mascote_image

    img = load_mascote_image(size=(60, 60))
    assert isinstance(img, Image.Image)
    assert img.size == (60, 60)

    assert load_mascote_image(resource_path=tmp_path / "inexistente.png") is None

    broken = tmp_path / "corrompido.png"
    broken.write_bytes(b"not an image")
    assert load_mascote_image(resource_path=broken) is None


def test_truncate_label_shortens_long_labels_cleanly() -> None:
    from arquivista.ui.charts import truncate_label

    assert truncate_label("Curto", max_len=24) == "Curto"
    long_text = "Professor Doutor Com Nome Extremamente Longo"
    shortened = truncate_label(long_text, max_len=24)
    assert len(shortened) <= 24
    assert shortened.endswith("…")


def test_render_dashboard_charts_renders_empty_and_populated_figures_with_high_contrast() -> None:
    from arquivista.ui.charts import render_dashboard_charts
    from arquivista.ui.theme import ARCHIE_THEME

    fig = Figure(figsize=(12, 4))
    canvas = FigureCanvasAgg(fig)

    # Empty DataFrame renders clean placeholder PNG without warnings
    render_dashboard_charts(fig, records_to_dataframe([]))
    buf_empty = io.BytesIO()
    canvas.print_png(buf_empty)
    assert buf_empty.getvalue().startswith(b"\x89PNG")
    assert any("Nenhum dado" in txt.get_text() for txt in fig.texts)

    # Populated DataFrame including an error record (erro=nan on valid rows in Pandas 3.1)
    records = _sample_records() + [
        ArticleRecord(
            arquivo="quebrado.pdf",
            caminho_completo="/acervo/quebrado.pdf",
            titulo="Erro na leitura",
            autor="",
            ano=None,
            palavras_chave=("IgnorarErro",),
            resumo="",
            erro="PDF corrompido",
            caminho_relativo="quebrado.pdf",
        )
    ]
    df = records_to_dataframe(records)
    render_dashboard_charts(fig, df)

    assert len(fig.axes) == 3
    titles = [ax.get_title() for ax in fig.axes]
    assert titles == ["Top 5 Autores", "Top 5 Anos", "Top 10 Palavras-Chave"]

    author_labels = [lbl.get_text() for lbl in fig.axes[0].get_yticklabels()]
    assert all(len(lbl) <= 24 for lbl in author_labels)
    assert "Autor não encontrado" not in author_labels
    assert "João da Silva" in author_labels

    year_labels = [lbl.get_text() for lbl in fig.axes[1].get_yticklabels()]
    assert year_labels == ["2020", "2024"]
    assert all(".0" not in lbl and "nan" not in lbl.lower() for lbl in year_labels)

    kw_labels = [lbl.get_text() for lbl in fig.axes[2].get_yticklabels()]
    assert "Educação" in kw_labels
    assert "Pesquisa" not in kw_labels
    assert "IgnorarErro" not in kw_labels

    # High contrast check on axis titles
    for ax in fig.axes:
        assert ax.title.get_color() == ARCHIE_THEME.text_primary

    buf_pop = io.BytesIO()
    canvas.print_png(buf_pop)
    assert buf_pop.getvalue().startswith(b"\x89PNG")


def test_presenter_select_folder_clears_previous_data_without_overwriting_status(
    tmp_path: Path,
) -> None:
    from arquivista.ui.presenter import LibraryPresenter

    presenter = LibraryPresenter()
    presenter.load_records(_sample_records())
    assert len(presenter.filtered_df) == 3
    presenter.select_row(0)
    assert presenter.selected_article is not None

    nova_pasta = tmp_path / "Artigos_UECE"
    nova_pasta.mkdir()
    status = presenter.select_folder(nova_pasta)

    assert presenter.selected_folder == nova_pasta
    assert presenter.full_df.empty
    assert presenter.filtered_df.empty
    assert presenter.selected_article is None
    assert presenter.criteria == FilterCriteria()
    assert "Artigos_UECE" in status
    assert "Processar" in status
    assert "Aguardando seleção de pasta" not in presenter.status_message
    assert presenter.status_message == status


def test_presenter_realtime_filters_year_validation_sorting_and_csv_export(
    tmp_path: Path,
) -> None:
    from arquivista.ui.presenter import LibraryPresenter

    presenter = LibraryPresenter()
    records = _sample_records()
    summary = ProcessingResult(
        records=records,
        total=3,
        from_cache=2,
        from_disk=1,
        errors=0,
        cancelled=False,
    )
    presenter.load_records(records, summary=summary)
    assert "3 artigos" in presenter.status_message
    assert "2 do cache" in presenter.status_message

    # Partial/invalid year during real-time typing returns inline error without crashing
    ok, msg = presenter.apply_filters(FilterCriteria(ano="202"))
    assert ok is False
    assert "2023" in msg
    assert len(presenter.filtered_df) == 3

    # Accent-insensitive filter updates rows cleanly
    ok, _ = presenter.apply_filters(FilterCriteria(titulo="educacao"))
    assert ok is True
    rows = presenter.get_table_rows()
    assert len(rows) == 1
    assert rows[0] == (
        "2020/artigo_educacao.pdf",
        "Educação Superior e Bibliotecas Digitais",
        "João da Silva | Professor Doutor Com Nome Extremamente Longo Para Testar Truncamento",
        "2020",
    )

    presenter.clear_filters()
    assert len(presenter.filtered_df) == 3
    all_rows = presenter.get_table_rows()
    assert all(".0" not in row[3] and "nan" not in row[3].lower() for row in all_rows)
    assert any(row[3] == "" for row in all_rows)

    # Toggle sort updates visual arrow and persists to CSV export
    col, asc = presenter.toggle_sort("ano")
    assert (col, asc) == ("ano", True)
    assert presenter.column_heading_label("ano") == "Ano ▲"
    assert presenter.column_heading_label("titulo") == "Título"

    col, asc = presenter.toggle_sort("ano")
    assert (col, asc) == ("ano", False)
    assert presenter.column_heading_label("ano") == "Ano ▼"

    csv_path = tmp_path / "exportado.csv"
    presenter.export_csv(csv_path)
    exported = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    assert list(exported["ano"]) == ["2024", "2020", ""]


def test_presenter_article_details_reactive_insights_and_open_pdf(monkeypatch) -> None:
    import arquivista.ui.presenter as presenter_mod
    from arquivista.ui.presenter import ArticleDetail, InsightsView, LibraryPresenter

    presenter = LibraryPresenter()
    with pytest.raises(ValueError, match="Nenhum artigo"):
        presenter.open_selected_pdf()

    presenter.load_records(_sample_records())
    detail0 = presenter.select_row(0)
    assert isinstance(detail0, ArticleDetail)
    assert detail0.titulo == "Educação Superior e Bibliotecas Digitais"
    assert detail0.ano_display == "2020"
    assert "bibliotecas universitárias" in detail0.resumo_display

    detail_no_abstract = presenter.select_row(2)
    assert detail_no_abstract is not None
    assert detail_no_abstract.ano_display == "Não informado"
    assert "não disponível" in detail_no_abstract.resumo_display.lower()

    # Reactive insights reflect active filter
    full_insights = presenter.get_insights()
    assert isinstance(full_insights, InsightsView)
    assert ("Educação", 2) in full_insights.top_terms
    assert len(full_insights.suggestions) > 0
    assert "Educação" in full_insights.summary_text

    presenter.apply_filters(FilterCriteria(titulo="Inteligência Artificial"))
    filtered_insights = presenter.get_insights()
    assert ("Educação", 1) in filtered_insights.top_terms
    assert ("Acessibilidade", 1) not in filtered_insights.top_terms

    # Opening selected PDF delegates to opener.open_pdf
    opened_paths: list[str] = []
    monkeypatch.setattr(presenter_mod, "open_pdf", lambda p: opened_paths.append(str(p)))
    presenter.select_row(0)
    presenter.open_selected_pdf()
    assert opened_paths == ["/acervo/2024/artigo_ia.pdf"]

    # Static AST check: theme.py, charts.py, presenter.py must remain 100% headless
    import arquivista.ui.charts as charts_mod
    import arquivista.ui.theme as theme_mod

    for mod in (theme_mod, charts_mod, presenter_mod):
        source = Path(mod.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in {"tkinter", "customtkinter"}
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in {"tkinter", "customtkinter"}
