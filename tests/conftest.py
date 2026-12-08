"""Shared pytest fixtures for Agente Arquivista v2.0."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Callable

import pymupdf
import pytest


def _escape_html_lines(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


@pytest.fixture
def make_academic_pdf(tmp_path: Path) -> Callable[..., Path]:
    """Create a synthetic Unicode-safe academic PDF using PyMuPDF insert_htmlbox."""

    def _create(
        filename: str = "artigo_teste.pdf",
        title: str = "Título de Artigo Acadêmico",
        authors: list[str] | None = None,
        year: int | None = 2024,
        keywords: str | list[str] | None = None,
        abstract: str | None = None,
        metadata: dict[str, str] | None = None,
        header_text: str | None = None,
        institution_lines: list[str] | None = None,
        extra_pages: list[str] | None = None,
        subdir: str | Path | None = None,
    ) -> Path:
        blocks: list[str] = []

        if header_text:
            blocks.append(
                f'<p style="font-size: 8pt; margin: 0 0 8pt 0;">{_escape_html_lines(header_text)}</p>'
            )

        blocks.append(
            f'<h1 style="font-size: 18pt; margin: 0 0 10pt 0;">{_escape_html_lines(title)}</h1>'
        )

        if authors:
            authors_line = ", ".join(_escape_html_lines(author) for author in authors)
            blocks.append(f'<p style="font-size: 11pt; margin: 0 0 6pt 0;">{authors_line}</p>')

        if institution_lines:
            for inst_line in institution_lines:
                blocks.append(
                    f'<p style="font-size: 9pt; margin: 0 0 4pt 0;">{_escape_html_lines(inst_line)}</p>'
                )

        if year is not None:
            blocks.append(
                f'<p style="font-size: 11pt; margin: 0 0 8pt 0;">Ano: {html.escape(str(year))}</p>'
            )

        if abstract:
            blocks.append(
                f'<p style="font-size: 11pt; margin: 0 0 8pt 0;"><b>Resumo:</b> {_escape_html_lines(abstract)}</p>'
            )

        if keywords:
            kw_text = "; ".join(keywords) if isinstance(keywords, list) else keywords
            blocks.append(
                f'<p style="font-size: 11pt; margin: 0;"><b>Palavras-chave:</b> {_escape_html_lines(kw_text)}</p>'
            )

        html_body = "\n".join(blocks)
        if subdir is not None:
            target_dir = tmp_path / subdir
            target_dir.mkdir(parents=True, exist_ok=True)
            pdf_path = target_dir / filename
        else:
            pdf_path = tmp_path / filename

        doc = pymupdf.open()
        try:
            page = doc.new_page(width=595, height=842)
            page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 792), html_body)

            for extra_text in extra_pages or []:
                extra_page = doc.new_page(width=595, height=842)
                extra_html = f'<p style="font-size: 11pt; margin: 0;">{_escape_html_lines(extra_text)}</p>'
                extra_page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 792), extra_html)

            if metadata:
                doc.set_metadata(metadata)
            doc.save(pdf_path)
        finally:
            doc.close()

        return pdf_path

    return _create
