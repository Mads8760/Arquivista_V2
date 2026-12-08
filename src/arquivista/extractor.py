"""PyMuPDF-based layout and metadata extraction for academic PDFs."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Callable

import pymupdf

from arquivista.models import ArticleRecord
from arquivista.parsing import (
    extract_abstract,
    extract_keywords,
    extract_year,
    is_valid_metadata_author,
    is_valid_metadata_title,
)
from arquivista.stopwords import normalize_text

_HEADER_NOISE_RE = re.compile(r"\b(?:issn|doi|vol\.|v\.\s*\d+|n\.\s*\d+)\b", re.IGNORECASE)
_SECTION_STOP_RE = re.compile(
    r"^(?:resumo|abstract|palavras[- ]?chave|keywords?|introdu[çc][ãa]o|introduction)(?:\s*[:\-–—]|$)",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\S+@\S+")
_FOOTNOTE_SUFFIX_RE = re.compile(r"(?<=[A-Za-zÀ-ÖØ-öø-ÿ])[\d*†‡]+(?=\b|[,;\s]|$)")
_AUTHOR_SPLIT_RE = re.compile(r"\s*(?:[,;]|(?:\s+(?:e|and|&)\s+))\s*", re.IGNORECASE)

_NAME_PARTICLES: frozenset[str] = frozenset(
    {"de", "da", "do", "dos", "das", "del", "della", "van", "von", "di", "du"}
)
_INSTITUTION_LINE_MARKERS: tuple[str, ...] = (
    "universidade",
    "faculdade",
    "instituto",
    "departamento",
    "campus",
    "programa de pos",
    "escola de",
    "centro de",
    "university",
    "faculty",
    "department",
    "institute",
    "college",
    "rua ",
    "av. ",
    "issn",
    "doi",
    "ano:",
)


def _extract_layout_lines(page: pymupdf.Page) -> list[tuple[float, float, str]]:
    """Return (y0, max_font_size, text) for each non-empty visual line on the page."""
    lines: list[tuple[float, float, str]] = []
    page_dict = page.get_text("dict")
    for block in page_dict.get("blocks", []):
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            raw_text = "".join(span.get("text", "") for span in spans).strip()
            text = unicodedata.normalize("NFKC", raw_text)
            if not text:
                continue
            sizes = [float(span.get("size", 0.0)) for span in spans if span.get("text", "").strip()]
            max_size = max(sizes) if sizes else 0.0
            y0 = float(line["bbox"][1])
            lines.append((y0, max_size, re.sub(r"\s+", " ", text)))
    return lines


def extract_title_from_layout(page: pymupdf.Page) -> str:
    """Extract the article title using the largest font size in the upper half of page 1."""
    lines = _extract_layout_lines(page)
    if not lines:
        return ""

    top_limit = float(page.rect.height) * 0.55
    top_lines = [entry for entry in lines if entry[0] <= top_limit] or lines
    non_header = [entry for entry in top_lines if not _HEADER_NOISE_RE.search(entry[2])]
    candidates = non_header or top_lines

    max_size = max(size for _, size, _ in candidates)
    threshold = max_size - 0.5

    title_parts: list[str] = []
    started = False
    for _, size, text in candidates:
        if size >= threshold:
            title_parts.append(text)
            started = True
        elif started:
            break

    return " ".join(title_parts).strip()


def _is_unicode_person_name(candidate: str) -> bool:
    tokens = [tok for tok in candidate.split() if tok]
    if len(tokens) < 2:
        return False

    capitalized_count = 0
    for token in tokens:
        lower = token.lower()
        if lower in _NAME_PARTICLES:
            continue
        letters_only = token.replace("-", "").replace("'", "").replace(".", "")
        if not letters_only or not letters_only.isalpha():
            return False
        if not token[0].isupper():
            return False
        capitalized_count += 1

    return capitalized_count >= 2


def extract_authors_from_layout(page: pymupdf.Page, title: str = "") -> str:
    """Extract Unicode author names below the title while filtering institutional lines."""
    lines = _extract_layout_lines(page)
    if not lines:
        return ""

    norm_title = normalize_text(title)
    max_size = max(size for _, size, _ in lines)

    start_idx = 0
    for idx, (_, size, text) in enumerate(lines):
        norm_line = normalize_text(text)
        if (norm_title and norm_line in norm_title) or size >= max_size - 0.5:
            start_idx = idx + 1
        elif start_idx > 0:
            break

    authors: list[str] = []
    seen: set[str] = set()

    for _, _, raw_text in lines[start_idx:]:
        if _SECTION_STOP_RE.match(raw_text):
            break

        cleaned_line = _EMAIL_RE.sub("", raw_text)
        cleaned_line = _FOOTNOTE_SUFFIX_RE.sub("", cleaned_line).strip()
        if not cleaned_line:
            continue

        norm_line = normalize_text(cleaned_line)
        if any(marker in norm_line for marker in _INSTITUTION_LINE_MARKERS):
            continue

        for part in _AUTHOR_SPLIT_RE.split(cleaned_line):
            candidate = re.sub(r"\s+", " ", part).strip(" ,;:-–—")
            if not _is_unicode_person_name(candidate):
                continue
            norm_candidate = normalize_text(candidate)
            if norm_candidate not in seen:
                seen.add(norm_candidate)
                authors.append(candidate)

    return " | ".join(authors)


def extract_pdf_metadata(
    pdf_path: Path | str,
    *,
    relative_path: str | None = None,
    max_pages: int = 3,
) -> ArticleRecord:
    """Extract structured academic metadata from a PDF with early-stop page reading."""
    path = Path(pdf_path)
    rel_path = relative_path if relative_path is not None else path.name
    try:
        with pymupdf.open(path) as doc:
            if doc.needs_pass:
                raise ValueError("PDF protegido por senha")
            metadata = doc.metadata or {}
            first_page = doc[0]
            first_page_text = unicodedata.normalize("NFKC", first_page.get_text("text"))

            meta_title = (metadata.get("title") or "").strip()
            if is_valid_metadata_title(meta_title):
                titulo = meta_title
            else:
                titulo = extract_title_from_layout(first_page) or "Título não encontrado"

            meta_author = (metadata.get("author") or "").strip()
            if is_valid_metadata_author(meta_author):
                autor = meta_author
            else:
                autor = extract_authors_from_layout(first_page, title=titulo) or "Autor não encontrado"

            ano = extract_year(first_page_text, metadata=metadata)
            resumo = extract_abstract(first_page_text)
            palavras_chave = extract_keywords(first_page_text)

            page_limit = min(len(doc), max(1, max_pages))
            for page_idx in range(1, page_limit):
                if resumo and palavras_chave:
                    break
                page_text = unicodedata.normalize("NFKC", doc[page_idx].get_text("text"))
                if not resumo:
                    resumo = extract_abstract(page_text)
                if not palavras_chave:
                    palavras_chave = extract_keywords(page_text)

            return ArticleRecord(
                arquivo=path.name,
                caminho_completo=str(path),
                titulo=titulo,
                autor=autor,
                ano=ano,
                palavras_chave=tuple(palavras_chave),
                resumo=resumo,
                erro=None,
                caminho_relativo=rel_path,
            )
    except Exception as exc:
        return ArticleRecord(
            arquivo=path.name,
            caminho_completo=str(path),
            titulo="Erro na leitura",
            autor="",
            ano=None,
            palavras_chave=(),
            resumo="",
            erro=str(exc),
            caminho_relativo=rel_path,
        )


def extract_folder(
    folder_path: Path | str,
    *,
    progress_callback: Callable[[int, int, str], None] | None = None,
    max_pages: int = 3,
) -> list[ArticleRecord]:
    """Process all PDFs in a folder without artificial delays, returning ArticleRecords."""
    folder = Path(folder_path)
    pdf_files = sorted(
        (entry for entry in folder.iterdir() if entry.is_file() and entry.suffix.lower() == ".pdf"),
        key=lambda p: p.name.lower(),
    )
    total = len(pdf_files)
    records: list[ArticleRecord] = []

    for index, pdf_path in enumerate(pdf_files, start=1):
        if progress_callback is not None:
            progress_callback(index, total, pdf_path.name)
        records.append(extract_pdf_metadata(pdf_path, max_pages=max_pages))

    return records
