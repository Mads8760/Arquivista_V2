"""Unit tests for accent-insensitive search, sorting, CSV export, and non-blocking PDF opener."""

from __future__ import annotations

import ast
import os
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from arquivista.models import ArticleRecord


def _sample_records() -> list[ArticleRecord]:
    return [
        ArticleRecord(
            arquivo="artigo_ia.pdf",
            caminho_completo="/acervo/2024/artigo_ia.pdf",
            titulo="IA (2024) [v1] + * C++",
            autor="Silva (Org.) | João da Silva",
            ano=2024,
            palavras_chave=("C++ [Avançado]*", "IA (Geral)", "Educação"),
            resumo="Resumo sobre inteligência artificial.",
            erro=None,
            caminho_relativo="2024/artigo_ia.pdf",
        ),
        ArticleRecord(
            arquivo="educacao.pdf",
            caminho_completo="/acervo/2020/educacao.pdf",
            titulo="Educação Superior no Brasil",
            autor="Mônica Andrade",
            ano=2020,
            palavras_chave=("Inteligência Artificial", "Catalogação"),
            resumo="Estudo sobre bibliotecas universitárias.",
            erro=None,
            caminho_relativo="2020/educacao.pdf",
        ),
        ArticleRecord(
            arquivo="sem_ano.pdf",
            caminho_completo="/acervo/sem_ano.pdf",
            titulo="Água e Sustentabilidade",
            autor="César Moura",
            ano=None,
            palavras_chave=(),
            resumo="",
            erro=None,
            caminho_relativo="sem_ano.pdf",
        ),
    ]


def test_records_to_dataframe_uses_nullable_int64_and_handles_empty() -> None:
    from arquivista.search import format_year, records_to_dataframe

    df = records_to_dataframe(_sample_records())
    assert str(df["ano"].dtype) == "Int64"
    assert len(df) == 3

    empty_df = records_to_dataframe([])
    assert empty_df.empty
    assert str(empty_df["ano"].dtype) == "Int64"

    assert format_year(2024) == "2024"
    assert format_year(None) == ""
    assert format_year(pd.NA) == ""
    assert format_year(float("nan")) == ""


def test_filter_articles_handles_regex_special_chars_literally() -> None:
    from arquivista.search import FilterCriteria, filter_articles, records_to_dataframe

    df = records_to_dataframe(_sample_records())
    snapshot = df.copy(deep=True)

    filtered = filter_articles(
        df,
        FilterCriteria(
            titulo="(2024) [v1] + *",
            autor="(Org.)",
            palavras_chave="C++ [Avançado]*",
        ),
    )
    assert list(filtered["arquivo"]) == ["artigo_ia.pdf"]
    # Input DataFrame must not be mutated
    assert list(df["arquivo"]) == list(snapshot["arquivo"])
    assert len(df) == len(snapshot)


def test_filter_articles_is_accent_and_case_insensitive_and_handles_edge_cases(
    tmp_path: Path,
) -> None:
    from arquivista.search import (
        FilterCriteria,
        export_articles_csv,
        filter_articles,
        records_to_dataframe,
        sort_articles,
    )

    df = records_to_dataframe(_sample_records())

    by_title = filter_articles(df, FilterCriteria(titulo="educacao"))
    assert list(by_title["arquivo"]) == ["educacao.pdf"]

    by_author = filter_articles(df, FilterCriteria(autor="joao"))
    assert list(by_author["arquivo"]) == ["artigo_ia.pdf"]

    by_kw = filter_articles(df, FilterCriteria(palavras_chave="inteligencia, catalogacao"))
    assert list(by_kw["arquivo"]) == ["educacao.pdf"]

    # Separator-only keywords filter is a no-op
    noop = filter_articles(df, FilterCriteria(palavras_chave=" , ; "))
    assert len(noop) == 3

    # Heterogeneous palavras_chave column values (list, tuple, single string, None)
    mixed_df = df.copy()
    mixed_df["palavras_chave"] = pd.Series(
        [["Educação"], "Catalogação", None], dtype=object
    )
    assert list(filter_articles(mixed_df, FilterCriteria(palavras_chave="catalogacao"))["arquivo"]) == [
        "educacao.pdf"
    ]

    # Empty DataFrame operations + year validation still runs on empty DataFrame
    empty_df = records_to_dataframe([])
    assert filter_articles(empty_df, FilterCriteria(titulo="educacao")).empty
    assert sort_articles(empty_df, "ano").empty
    out_csv = export_articles_csv(empty_df, tmp_path / "empty.csv")
    assert out_csv.is_file()
    with pytest.raises(ValueError, match="2023"):
        filter_articles(empty_df, FilterCriteria(ano="invalido"))

    # Regression GAP-01: combined filter reducing to 0 rows + palavras_chave must preserve columns
    zero_combined = filter_articles(
        df, FilterCriteria(titulo="nao_existe_em_lugar_algum", palavras_chave="educacao")
    )
    assert zero_combined.empty
    assert list(zero_combined.columns) == list(df.columns)
    assert str(zero_combined["ano"].dtype) == "Int64"
    assert sort_articles(zero_combined, "ano").empty
    csv_zero = export_articles_csv(zero_combined, tmp_path / "zero_combined.csv")
    assert csv_zero.is_file()

    # Sorting by palavras_chave column keeps empty/null keywords last
    by_kw_sorted = sort_articles(df, "palavras_chave", ascending=True)
    assert list(by_kw_sorted["arquivo"]) == ["artigo_ia.pdf", "educacao.pdf", "sem_ano.pdf"]


def test_parse_year_filter_and_filter_articles_exact_range_and_empty() -> None:
    from arquivista.search import (
        FilterCriteria,
        filter_articles,
        parse_year_filter,
        records_to_dataframe,
    )

    assert parse_year_filter("") is None
    assert parse_year_filter("   ") is None
    assert parse_year_filter("2023") == (2023, 2023)
    assert parse_year_filter("2020-2024") == (2020, 2024)
    assert parse_year_filter("2020 – 2024") == (2020, 2024)

    df = records_to_dataframe(_sample_records())
    assert len(filter_articles(df, FilterCriteria(ano="   "))) == 3
    assert list(filter_articles(df, FilterCriteria(ano="2024"))["arquivo"]) == ["artigo_ia.pdf"]
    assert list(filter_articles(df, FilterCriteria(ano="2020-2024"))["arquivo"]) == [
        "artigo_ia.pdf",
        "educacao.pdf",
    ]


@pytest.mark.parametrize("bad_year", ["abc", "2024-2020", "202", "2020-2024-2025", "2020-"])
def test_parse_year_filter_rejects_invalid_inputs_with_friendly_error(bad_year: str) -> None:
    from arquivista.search import parse_year_filter

    with pytest.raises(ValueError, match=r"2023|2020-2024"):
        parse_year_filter(bad_year)


def test_sort_articles_orders_year_numerically_with_nulls_last_and_text_accent_insensitively() -> None:
    from arquivista.search import records_to_dataframe, sort_articles

    df = records_to_dataframe(_sample_records())

    asc_year = sort_articles(df, "ano", ascending=True)
    assert list(asc_year["arquivo"]) == ["educacao.pdf", "artigo_ia.pdf", "sem_ano.pdf"]
    assert pd.isna(asc_year["ano"].iloc[-1])

    desc_year = sort_articles(df, "ano", ascending=False)
    assert list(desc_year["arquivo"]) == ["artigo_ia.pdf", "educacao.pdf", "sem_ano.pdf"]
    assert pd.isna(desc_year["ano"].iloc[-1])

    # Text sorting ignores accents and preserves nulls LAST in both directions
    text_df = pd.DataFrame(
        {
            "titulo": pd.Series(["Zebra", None, "Água", "Biblioteca"], dtype="string"),
            "ano": pd.Series([2020, 2021, 2022, 2023], dtype="Int64"),
        }
    )
    asc_text = sort_articles(text_df, "titulo", ascending=True)
    assert list(asc_text["titulo"].iloc[:3]) == ["Água", "Biblioteca", "Zebra"]
    assert pd.isna(asc_text["titulo"].iloc[-1])

    desc_text = sort_articles(text_df, "titulo", ascending=False)
    assert list(desc_text["titulo"].iloc[:3]) == ["Zebra", "Biblioteca", "Água"]
    assert pd.isna(desc_text["titulo"].iloc[-1])

    with pytest.raises(ValueError):
        sort_articles(df, "coluna_inexistente")


def test_export_articles_csv_preserves_filter_sort_order_utf8_bom_and_clean_year(
    tmp_path: Path,
) -> None:
    from arquivista.search import (
        FilterCriteria,
        export_articles_csv,
        filter_articles,
        records_to_dataframe,
        sort_articles,
    )

    records = _sample_records()
    df = records_to_dataframe(records)
    # Include heterogeneous string/None keyword values to ensure safe formatting
    df.at[2, "palavras_chave"] = "Sustentabilidade"

    filtered = filter_articles(df, FilterCriteria(titulo=""))
    ordered = sort_articles(filtered, "ano", ascending=False)

    csv_path = tmp_path / "exports" / "resultados.csv"
    exported = export_articles_csv(ordered, csv_path)
    assert exported == csv_path

    raw_bytes = csv_path.read_bytes()
    assert raw_bytes.startswith(b"\xef\xbb\xbf")

    reloaded = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    assert list(reloaded.columns) == [
        "arquivo",
        "caminho_relativo",
        "titulo",
        "autor",
        "ano",
        "palavras_chave",
        "resumo",
    ]
    assert list(reloaded["arquivo"]) == ["artigo_ia.pdf", "educacao.pdf", "sem_ano.pdf"]
    assert list(reloaded["ano"]) == ["2024", "2020", ""]
    assert reloaded.loc[0, "palavras_chave"] == "C++ [Avançado]*, IA (Geral), Educação"
    assert reloaded.loc[2, "palavras_chave"] == "Sustentabilidade"


def test_open_pdf_dispatches_non_blocking_per_platform_and_validates_missing_file(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import arquivista.opener as opener_mod
    from arquivista.opener import open_pdf

    with pytest.raises(FileNotFoundError):
        open_pdf(tmp_path / "nao_existe.pdf")

    with pytest.raises(FileNotFoundError):
        open_pdf(tmp_path)

    nested_dir = tmp_path / "2024" / "subpasta"
    nested_dir.mkdir(parents=True)
    pdf_path = nested_dir / "artigo.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n")

    win_calls: list[str] = []
    popen_calls: list[list[str]] = []

    monkeypatch.setattr(os, "startfile", lambda p: win_calls.append(p), raising=False)
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **kw: popen_calls.append(list(cmd)))

    monkeypatch.setattr(sys, "platform", "win32")
    open_pdf(pdf_path)
    assert win_calls == [str(pdf_path)]

    monkeypatch.setattr(sys, "platform", "darwin")
    open_pdf(pdf_path)
    assert popen_calls[-1] == ["open", str(pdf_path)]

    monkeypatch.setattr(sys, "platform", "linux")
    open_pdf(pdf_path)
    assert popen_calls[-1] == ["xdg-open", str(pdf_path)]

    # Static AST check: opener.py must never call subprocess.run
    source = Path(opener_mod.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr != "run"
