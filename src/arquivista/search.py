"""Accent-insensitive search, sorting, nullable year handling, and CSV export."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Sequence

import pandas as pd

from arquivista.models import ArticleRecord
from arquivista.stopwords import normalize_text

COLUMNS: tuple[str, ...] = (
    "arquivo",
    "caminho_relativo",
    "caminho_completo",
    "titulo",
    "autor",
    "ano",
    "palavras_chave",
    "resumo",
    "erro",
)

EXPORT_COLUMNS: tuple[str, ...] = (
    "arquivo",
    "caminho_relativo",
    "titulo",
    "autor",
    "ano",
    "palavras_chave",
    "resumo",
)

_EXACT_YEAR_RE = re.compile(r"^(\d{4})$")
_RANGE_YEAR_RE = re.compile(r"^(\d{4})\s*[-–]\s*(\d{4})$")
_KEYWORD_FILTER_SPLIT_RE = re.compile(r"[,;]+")


@dataclass(frozen=True, slots=True)
class FilterCriteria:
    """User-provided filter values for searching cataloged articles."""

    titulo: str = ""
    autor: str = ""
    ano: str = ""
    palavras_chave: str = ""


def format_year(value: object) -> str:
    """Format a nullable year value as 'YYYY' or empty string (never '.0' or 'nan')."""
    if value is None or pd.isna(value):
        return ""
    return str(int(value))


def _iter_keywords(value: object) -> tuple[str, ...]:
    """Safely normalize heterogeneous keyword cell values into a tuple of strings."""
    if isinstance(value, (tuple, list)):
        return tuple(str(item).strip() for item in value if item is not None and str(item).strip())
    if value is None or pd.isna(value):
        return ()
    text = str(value).strip()
    return (text,) if text else ()


def records_to_dataframe(records: Sequence[ArticleRecord]) -> pd.DataFrame:
    """Convert ArticleRecord sequence into a DataFrame with nullable Int64 year dtype."""
    if not records:
        df = pd.DataFrame(columns=list(COLUMNS))
        df["ano"] = df["ano"].astype("Int64")
        return df

    rows = [
        {
            "arquivo": rec.arquivo,
            "caminho_relativo": rec.caminho_relativo or rec.arquivo,
            "caminho_completo": rec.caminho_completo,
            "titulo": rec.titulo,
            "autor": rec.autor,
            "ano": rec.ano,
            "palavras_chave": tuple(rec.palavras_chave),
            "resumo": rec.resumo,
            "erro": rec.erro,
        }
        for rec in records
    ]
    df = pd.DataFrame(rows, columns=list(COLUMNS))
    df["ano"] = df["ano"].astype("Int64")
    return df


def parse_year_filter(raw: str) -> tuple[int, int] | None:
    """Parse exact year ('2023') or year range ('2020-2024'); return None when empty."""
    cleaned = raw.strip()
    if not cleaned:
        return None

    exact_match = _EXACT_YEAR_RE.match(cleaned)
    if exact_match:
        year = int(exact_match.group(1))
        return (year, year)

    range_match = _RANGE_YEAR_RE.match(cleaned)
    if range_match:
        start, end = int(range_match.group(1)), int(range_match.group(2))
        if start > end:
            raise ValueError(
                f"Intervalo de anos inválido ('{cleaned}'): o ano inicial deve ser menor ou igual ao final (ex.: 2020-2024)."
            )
        return (start, end)

    raise ValueError(
        f"Formato de ano inválido ('{cleaned}'): informe um ano de 4 dígitos (ex.: 2023) ou um intervalo (ex.: 2020-2024)."
    )


def _match_text_column(series: pd.Series, query: str) -> pd.Series:
    norm_query = normalize_text(query)
    normalized_values = series.fillna("").astype(str).map(normalize_text)
    return normalized_values.str.contains(norm_query, case=False, na=False, regex=False)


def filter_articles(df: pd.DataFrame, criteria: FilterCriteria) -> pd.DataFrame:
    """Filter articles literally and accent-insensitively without mutating input df."""
    year_range = parse_year_filter(criteria.ano)
    result = df.copy()
    if result.empty:
        return result

    if criteria.titulo.strip():
        result = result[_match_text_column(result["titulo"], criteria.titulo)]

    if criteria.autor.strip():
        result = result[_match_text_column(result["autor"], criteria.autor)]

    if year_range is not None:
        start, end = year_range
        result = result[result["ano"].notna() & result["ano"].between(start, end)]

    if criteria.palavras_chave.strip() and not result.empty:
        terms = [
            normalize_text(part)
            for part in _KEYWORD_FILTER_SPLIT_RE.split(criteria.palavras_chave)
            if normalize_text(part)
        ]
        if terms:
            mask = pd.Series(
                [
                    any(
                        term in normalize_text(kw)
                        for kw in _iter_keywords(cell)
                        for term in terms
                    )
                    for cell in result["palavras_chave"]
                ],
                index=result.index,
                dtype=bool,
            )
            result = result[mask]

    return result.reset_index(drop=True)


def _sort_key_series(series: pd.Series) -> pd.Series:
    values: list[object] = []
    for item in series:
        if isinstance(item, (tuple, list)):
            joined = ", ".join(_iter_keywords(item))
            values.append(normalize_text(joined) if joined else pd.NA)
        elif item is None or pd.isna(item):
            values.append(pd.NA)
        else:
            values.append(normalize_text(str(item)))
    return pd.Series(values, index=series.index, dtype="string")


def sort_articles(df: pd.DataFrame, column: str, *, ascending: bool = True) -> pd.DataFrame:
    """Sort DataFrame by column keeping null values last in both directions."""
    if column not in df.columns:
        raise ValueError(f"Coluna inválida para ordenação: '{column}'")
    if df.empty:
        return df.copy()

    if column == "ano":
        sorted_df = df.sort_values(by="ano", ascending=ascending, na_position="last")
    else:
        sorted_df = df.sort_values(
            by=column,
            ascending=ascending,
            na_position="last",
            key=_sort_key_series,
        )
    return sorted_df.reset_index(drop=True)


def export_articles_csv(df: pd.DataFrame, output_path: Path | str) -> Path:
    """Export filtered/sorted DataFrame to Excel-compatible UTF-8 BOM CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    export_df = df.loc[:, list(EXPORT_COLUMNS)].copy()
    export_df["ano"] = export_df["ano"].map(format_year)
    export_df["palavras_chave"] = export_df["palavras_chave"].map(
        lambda cell: ", ".join(_iter_keywords(cell))
    )
    export_df.to_csv(path, index=False, encoding="utf-8-sig")
    return path
