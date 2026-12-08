"""Shared pytest fixtures for Agente Arquivista v2.0."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Callable

import pymupdf
import pytest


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
    ) -> Path:
        blocks: list[str] = [
            f'<h1 style="font-size: 18pt; margin: 0 0 10pt 0;">{html.escape(title)}</h1>'
        ]

        if authors:
            authors_line = ", ".join(html.escape(author) for author in authors)
            blocks.append(f'<p style="font-size: 11pt; margin: 0 0 6pt 0;">{authors_line}</p>')

        if year is not None:
            blocks.append(
                f'<p style="font-size: 11pt; margin: 0 0 8pt 0;">Ano: {html.escape(str(year))}</p>'
            )

        if abstract:
            blocks.append(
                f'<p style="font-size: 11pt; margin: 0 0 8pt 0;"><b>Resumo:</b> {html.escape(abstract)}</p>'
            )

        if keywords:
            kw_text = "; ".join(keywords) if isinstance(keywords, list) else keywords
            blocks.append(
                f'<p style="font-size: 11pt; margin: 0;"><b>Palavras-chave:</b> {html.escape(kw_text)}</p>'
            )

        html_body = "\n".join(blocks)
        pdf_path = tmp_path / filename

        doc = pymupdf.open()
        try:
            page = doc.new_page(width=595, height=842)
            page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 792), html_body)
            if metadata:
                doc.set_metadata(metadata)
            doc.save(pdf_path)
        finally:
            doc.close()

        return pdf_path

    return _create
