"""Headless OOP Matplotlib dashboard charts with WCAG-friendly high contrast."""

from __future__ import annotations

from collections import Counter

from matplotlib.figure import Figure
import pandas as pd

from arquivista.analytics import count_term_frequencies
from arquivista.models import ArticleRecord
from arquivista.ui.theme import ARCHIE_THEME, ArchieTheme

_IGNORED_AUTHORS: frozenset[str] = frozenset({"", "autor não encontrado"})


def truncate_label(text: str, max_len: int = 24) -> str:
    """Truncate long chart labels cleanly with an ellipsis."""
    cleaned = text.strip()
    if len(cleaned) <= max_len:
        return cleaned
    if max_len <= 1:
        return "…"
    return f"{cleaned[: max_len - 1].rstrip()}…"


def _extract_valid_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    if "erro" in df.columns:
        return df[df["erro"].isna()]
    return df


def _dataframe_to_records(valid_df: pd.DataFrame) -> list[ArticleRecord]:
    records: list[ArticleRecord] = []
    for _, row in valid_df.iterrows():
        raw_kws = row.get("palavras_chave", ())
        if isinstance(raw_kws, (tuple, list)):
            kws = tuple(str(k) for k in raw_kws if k is not None and str(k).strip())
        elif raw_kws is not None and not pd.isna(raw_kws) and str(raw_kws).strip():
            kws = (str(raw_kws).strip(),)
        else:
            kws = ()
        raw_year = row.get("ano", None)
        ano = int(raw_year) if raw_year is not None and not pd.isna(raw_year) else None
        records.append(
            ArticleRecord(
                arquivo=str(row.get("arquivo", "")),
                caminho_completo=str(row.get("caminho_completo", "")),
                titulo=str(row.get("titulo", "")),
                autor=str(row.get("autor", "")),
                ano=ano,
                palavras_chave=kws,
                resumo=str(row.get("resumo", "")),
                erro=None,
                caminho_relativo=str(row.get("caminho_relativo", "")),
            )
        )
    return records


def _style_axis(ax, title: str, theme: ArchieTheme) -> None:
    ax.set_facecolor(theme.bg_surface)
    ax.set_title(title, color=theme.text_primary, fontsize=11, fontweight="bold", pad=8)
    ax.tick_params(axis="both", labelsize=9, colors=theme.text_primary)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(theme.border)
    ax.spines["bottom"].set_color(theme.border)


def _render_empty_subplot(ax, title: str, theme: ArchieTheme) -> None:
    _style_axis(ax, title, theme)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(
        0.5,
        0.5,
        "Sem dados",
        ha="center",
        va="center",
        color=theme.text_muted,
        fontsize=10,
        transform=ax.transAxes,
    )


def render_dashboard_charts(
    fig: Figure,
    df: pd.DataFrame,
    *,
    theme: ArchieTheme = ARCHIE_THEME,
) -> None:
    """Render Top 5 Authors, Top 5 Years, and Top 10 Keywords into an OOP Figure."""
    fig.clear()
    fig.set_layout_engine("constrained")
    fig.patch.set_facecolor(theme.bg_surface)

    valid_df = _extract_valid_df(df)
    if valid_df.empty:
        fig.text(
            0.5,
            0.5,
            "Nenhum dado disponível para gerar gráficos.",
            ha="center",
            va="center",
            color=theme.text_muted,
            fontsize=12,
            fontweight="bold",
        )
        return

    # 1. Top 5 Autores
    ax1 = fig.add_subplot(1, 3, 1)
    author_counts: Counter[str] = Counter()
    if "autor" in valid_df.columns:
        for entry in valid_df["autor"].dropna():
            for raw_author in str(entry).split(" | "):
                name = raw_author.strip()
                if name.lower() not in _IGNORED_AUTHORS:
                    author_counts[name] += 1

    top_authors = sorted(author_counts.items(), key=lambda item: (-item[1], item[0].lower()))[:5]
    if top_authors:
        labels = [truncate_label(name, 24) for name, _ in top_authors]
        values = [count for _, count in top_authors]
        ax1.barh(labels, values, color=theme.chart_bar_authors)
        ax1.invert_yaxis()
        _style_axis(ax1, "Top 5 Autores", theme)
    else:
        _render_empty_subplot(ax1, "Top 5 Autores", theme)

    # 2. Top 5 Anos (5 mais frequentes ordenados cronologicamente)
    ax2 = fig.add_subplot(1, 3, 2)
    if "ano" in valid_df.columns and not valid_df["ano"].dropna().empty:
        years_int = valid_df["ano"].dropna().astype(int)
        top_years = years_int.value_counts().head(5).sort_index()
        labels = [str(int(year)) for year in top_years.index]
        values = [int(count) for count in top_years.values]
        ax2.barh(labels, values, color=theme.chart_bar_years)
        _style_axis(ax2, "Top 5 Anos", theme)
    else:
        _render_empty_subplot(ax2, "Top 5 Anos", theme)

    # 3. Top 10 Palavras-Chave (reutilizando analytics.count_term_frequencies)
    ax3 = fig.add_subplot(1, 3, 3)
    records = _dataframe_to_records(valid_df)
    top_keywords = count_term_frequencies(records, top_n=10)
    if top_keywords:
        labels = [truncate_label(term, 24) for term, _ in top_keywords]
        values = [count for _, count in top_keywords]
        ax3.barh(labels, values, color=theme.chart_bar_keywords)
        ax3.invert_yaxis()
        _style_axis(ax3, "Top 10 Palavras-Chave", theme)
    else:
        _render_empty_subplot(ax3, "Top 10 Palavras-Chave", theme)
