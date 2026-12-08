"""Headless presentation state and actions controller (MVP Presenter)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import pandas as pd

from arquivista.analytics import (
    ResearchSuggestion,
    analyze_cooccurrence,
    count_term_frequencies,
    suggest_research_topics,
)
from arquivista.models import ArticleRecord
from arquivista.opener import open_pdf
from arquivista.pipeline import ProcessingResult
from arquivista.search import (
    FilterCriteria,
    export_articles_csv,
    filter_articles,
    format_year,
    records_to_dataframe,
    sort_articles,
)

TABLE_COLUMN_LABELS: dict[str, str] = {
    "caminho_relativo": "Arquivo",
    "titulo": "Título",
    "autor": "Autor",
    "ano": "Ano",
}


@dataclass(frozen=True, slots=True)
class ArticleDetail:
    """Formatted article metadata for the details side panel."""

    titulo: str
    autor: str
    ano_display: str
    caminho_relativo: str
    caminho_completo: str
    palavras_chave_display: str
    resumo_display: str
    erro: str | None = None


@dataclass(frozen=True, slots=True)
class InsightsView:
    """Reactive Archie insights computed over the currently filtered articles."""

    top_terms: list[tuple[str, int]]
    cooccurrences: list[tuple[tuple[str, str], int]]
    suggestions: list[ResearchSuggestion]
    summary_text: str


class LibraryPresenter:
    """Decoupled UI state manager for folder selection, filters, sorting, details, and insights."""

    def __init__(self) -> None:
        self.selected_folder: Path | None = None
        self.status_message: str = "Aguardando seleção de pasta..."
        self.records: list[ArticleRecord] = []
        self._records_by_path: dict[str, ArticleRecord] = {}
        self.full_df: pd.DataFrame = records_to_dataframe([])
        self.filtered_df: pd.DataFrame = records_to_dataframe([])
        self.sort_column: str | None = None
        self.sort_ascending: bool = True
        self.criteria: FilterCriteria = FilterCriteria()
        self.selected_article: ArticleDetail | None = None
        self.last_error: str | None = None

    def select_folder(self, folder: Path | str) -> str:
        """Select a library folder, clearing prior results without overwriting status."""
        path = Path(folder)
        self.selected_folder = path
        self.records = []
        self._records_by_path = {}
        self.full_df = records_to_dataframe([])
        self.filtered_df = records_to_dataframe([])
        self.sort_column = None
        self.sort_ascending = True
        self.criteria = FilterCriteria()
        self.selected_article = None
        self.last_error = None
        self.status_message = f"Pasta selecionada: {path.name}. Clique em 'Processar PDFs'."
        return self.status_message

    def load_records(
        self,
        records: Sequence[ArticleRecord],
        *,
        summary: ProcessingResult | None = None,
    ) -> None:
        """Load extracted records into the presenter and update status message."""
        self.records = list(records)
        self._records_by_path = {rec.caminho_completo: rec for rec in self.records}
        self.full_df = records_to_dataframe(self.records)
        self.criteria = FilterCriteria()
        self.selected_article = None
        self.last_error = None

        df = self.full_df.copy()
        if self.sort_column is not None:
            df = sort_articles(df, self.sort_column, ascending=self.sort_ascending)
        self.filtered_df = df

        if summary is not None:
            prefix = "Processamento cancelado" if summary.cancelled else "Processamento concluído"
            err_suffix = f", {summary.errors} com erro" if summary.errors else ""
            self.status_message = (
                f"{prefix}: {len(self.records)} artigos "
                f"({summary.from_cache} do cache, {summary.from_disk} lidos do disco{err_suffix})."
            )
        else:
            self.status_message = f"{len(self.records)} artigos carregados."

    def apply_filters(self, criteria: FilterCriteria) -> tuple[bool, str]:
        """Apply filter criteria with inline validation; preserve table on invalid year."""
        try:
            filtered = filter_articles(self.full_df, criteria)
        except ValueError as exc:
            self.last_error = str(exc)
            return False, str(exc)

        if self.sort_column is not None:
            filtered = sort_articles(filtered, self.sort_column, ascending=self.sort_ascending)

        self.criteria = criteria
        self.filtered_df = filtered
        self.selected_article = None
        self.last_error = None
        self.status_message = f"Exibindo {len(self.filtered_df)} de {len(self.full_df)} artigos."
        return True, self.status_message

    def clear_filters(self) -> None:
        """Reset active filters while keeping current sort order."""
        self.apply_filters(FilterCriteria())

    def toggle_sort(self, column: str) -> tuple[str, bool]:
        """Toggle sort direction for column and persist order in filtered_df."""
        if self.sort_column == column:
            self.sort_ascending = not self.sort_ascending
        else:
            self.sort_column = column
            self.sort_ascending = True

        self.filtered_df = sort_articles(
            self.filtered_df,
            self.sort_column,
            ascending=self.sort_ascending,
        )
        self.selected_article = None
        return self.sort_column, self.sort_ascending

    def column_heading_label(self, column: str) -> str:
        """Return display heading with ▲/▼ indicator when the column is sorted."""
        base = TABLE_COLUMN_LABELS.get(column, column)
        if self.sort_column == column:
            arrow = "▲" if self.sort_ascending else "▼"
            return f"{base} {arrow}"
        return base

    def get_table_rows(self) -> list[tuple[str, str, str, str]]:
        """Return formatted table rows (caminho_relativo, titulo, autor, ano_str)."""
        if self.filtered_df.empty:
            return []
        rows: list[tuple[str, str, str, str]] = []
        for _, row in self.filtered_df.iterrows():
            rows.append(
                (
                    str(row.get("caminho_relativo", "")),
                    str(row.get("titulo", "")),
                    str(row.get("autor", "")),
                    format_year(row.get("ano", None)),
                )
            )
        return rows

    def select_row(self, index: int) -> ArticleDetail | None:
        """Select a visible row by index and build its ArticleDetail."""
        if index < 0 or index >= len(self.filtered_df):
            self.selected_article = None
            return None

        row = self.filtered_df.iloc[index]
        ano_str = format_year(row.get("ano", None))
        raw_kws = row.get("palavras_chave", ())
        kws_str = ", ".join(raw_kws) if isinstance(raw_kws, (tuple, list)) and raw_kws else "Nenhuma palavra-chave extraída."
        raw_resumo = str(row.get("resumo", "") or "").strip()
        resumo_str = raw_resumo if raw_resumo else "Resumo não disponível para este artigo."
        raw_err = row.get("erro", None)
        erro = None if raw_err is None or pd.isna(raw_err) else str(raw_err)

        detail = ArticleDetail(
            titulo=str(row.get("titulo", "")),
            autor=str(row.get("autor", "")),
            ano_display=ano_str if ano_str else "Não informado",
            caminho_relativo=str(row.get("caminho_relativo", "")),
            caminho_completo=str(row.get("caminho_completo", "")),
            palavras_chave_display=kws_str,
            resumo_display=resumo_str,
            erro=erro,
        )
        self.selected_article = detail
        return detail

    def _visible_records(self) -> list[ArticleRecord]:
        if self.filtered_df.empty:
            return []
        visible: list[ArticleRecord] = []
        for path in self.filtered_df["caminho_completo"]:
            rec = self._records_by_path.get(str(path))
            if rec is not None:
                visible.append(rec)
        return visible

    def get_insights(self) -> InsightsView:
        """Compute reactive term frequency, co-occurrence, and suggestions for visible rows."""
        visible = self._visible_records()
        top_terms = count_term_frequencies(visible, top_n=10)
        cooccurrences = analyze_cooccurrence(visible, top_n=10)
        suggestions = suggest_research_topics(visible, max_suggestions=5)

        lines: list[str] = []
        if not visible:
            lines.append("Processe uma pasta ou ajuste os filtros para ver os insights do Archie.")
        else:
            lines.append(f"=== Insights do Archie ({len(visible)} artigos analisados) ===")
            lines.append("")
            lines.append("1. Termos Mais Frequentes:")
            if top_terms:
                for term, count in top_terms:
                    lines.append(f"   • {term}: {count} {'artigo' if count == 1 else 'artigos'}")
            else:
                lines.append("   Nenhum termo relevante encontrado.")

            lines.append("")
            lines.append("2. Pares de Palavras-Chave Co-ocorrentes:")
            if cooccurrences:
                for (left, right), count in cooccurrences:
                    lines.append(f"   • {left} + {right}: {count}x")
            else:
                lines.append("   Nenhum par co-ocorrente encontrado.")

            lines.append("")
            lines.append("3. Sugestões de Temas e Lacunas de Pesquisa:")
            if suggestions:
                label_map = {
                    "lacuna": "Lacuna",
                    "emergente": "Tema Emergente",
                    "aprofundamento": "Aprofundamento",
                }
                for item in suggestions:
                    lines.append(f"   [{label_map[item.categoria]}] {item.mensagem}")
            else:
                lines.append("   Nenhuma sugestão disponível para este conjunto.")

        return InsightsView(
            top_terms=top_terms,
            cooccurrences=cooccurrences,
            suggestions=suggestions,
            summary_text="\n".join(lines),
        )

    def export_csv(self, output_path: Path | str) -> Path:
        """Export currently filtered and sorted results to UTF-8 BOM CSV."""
        return export_articles_csv(self.filtered_df, output_path)

    def open_selected_pdf(self) -> None:
        """Open the currently selected article PDF using the non-blocking OS opener."""
        if self.selected_article is None:
            raise ValueError("Nenhum artigo selecionado para abrir.")
        open_pdf(self.selected_article.caminho_completo)
