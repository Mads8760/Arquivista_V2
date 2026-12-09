"""Pure parsing heuristics for academic PDF metadata and text sections."""

from __future__ import annotations

import re
from datetime import date
from typing import Mapping

from arquivista.stopwords import STOPWORDS, normalize_text

_MIN_VALID_YEAR = 1900

_INVALID_TITLE_PREFIXES: tuple[str, ...] = (
    "microsoft word",
    "microsoft powerpoint",
    "untitled",
    "sem titulo",
    "slide ",
    "issn",
    "doi",
)

_FILENAME_EXT_RE = re.compile(r"\.(?:pdf|docx?|pptx?|xlsx?|rtf|txt)$", re.IGNORECASE)
_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$", re.IGNORECASE)

_INVALID_AUTHOR_EXACT: frozenset[str] = frozenset(
    {
        "samsung",
        "windows user",
        "administrator",
        "admin",
        "user",
        "usuario",
        "microsoft office user",
        "microsoft",
        "adobe",
        "hp",
        "dell",
        "lenovo",
        "acer",
        "asus",
        "owner",
        "unknown",
    }
)

_INSTITUTION_MARKERS: tuple[str, ...] = (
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
)

_PUBLICATION_LINE_RE = re.compile(
    r"(?:\bv\.|\bvol\.|\bn\.|\bissn\b|\bdoi\b|\bpublicado\b|\bpublished\b"
    r"|\brecebido\b|\baceito\b|\bano\s*:|©|\bcopyright\b)",
    re.IGNORECASE,
)
_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
_PDF_DATE_RE = re.compile(r"D:(\d{4})")

_KEYWORDS_LABEL_RE = re.compile(
    r"^(?:palavras[- ]?chave|keywords?|key[- ]?words|termos[- ]?chave)(?:\s*[:\-–—]\s*(.*)|\s*)$",
    re.IGNORECASE,
)
_SECTION_BOUNDARY_RE = re.compile(
    r"^(?:(?:resumo|abstract|introdu[çc][ãa]o|introduction|refer[êe]ncias|references"
    r"|sum[áa]rio)(?:\s*[:\-–—]|$)"
    r"|(?:issn|doi|copyright|©|recebido|received|aceito|accepted)\b"
    r"|\d{1,2}\.\s+[A-Za-zÀ-ÿ])",
    re.IGNORECASE,
)
_KEYWORD_SPLIT_RE = re.compile(r"[,;•–—|]+")
_DOTTED_ACRONYM_RE = re.compile(r"(?:[A-Za-z]\.){2,}$|Ph\.D\.$")
_MAX_KEYWORD_LINES = 5
_MAX_KEYWORD_LENGTH = 60
_MAX_KEYWORD_WORDS = 6
_KEYWORD_CITATION_RE = re.compile(r"\[\d+")
_KEYWORD_URL_OR_EMAIL_RE = re.compile(r"(?:https?://|www\.|@)", re.IGNORECASE)
_KEYWORD_SENTENCE_BREAK_RE = re.compile(r"(?<!\b[A-Za-z])(?<!Ph\.D)\.\s+")
_KEYWORD_INLINE_STOP_RE = re.compile(
    r"(?<!\b[A-Za-z])(?<!Ph\.D)\.\s+(?=(?:\d{1,2}\.\s+\S|\S+(?:\s+\S+){3,}))"
)
_KEYWORD_BOILERPLATE_MARKERS: tuple[str, ...] = (
    "copyright",
    "printed in",
    "all rights reserved",
    "doi:",
    "issn",
)
_KEYWORD_PROSE_PREFIXES: tuple[str, ...] = (
    "in this article",
    "in this paper",
    "this article",
    "this paper",
    "este artigo",
    "neste artigo",
    "a discussion",
    "the aim of",
    "finally",
)

_ABSTRACT_START_RE = re.compile(r"^(?:resumo|abstract)\s*[:\-–—]?\s*(.*)$", re.IGNORECASE)
_ABSTRACT_STOP_RE = re.compile(
    r"^(?:palavras[- ]?chave|keywords?|key[- ]?words|termos[- ]?chave"
    r"|introdu[çc][ãa]o|introduction|\d+\.\s+\w+)(?:\s*[:\-–—]|$)",
    re.IGNORECASE,
)


def is_valid_metadata_title(title: str) -> bool:
    """Return True when a PDF metadata title looks like an actual article title."""
    cleaned = title.strip()
    if len(cleaned) < 4:
        return False
    if _FILENAME_EXT_RE.search(cleaned) or _DOI_RE.match(cleaned):
        return False

    norm = normalize_text(cleaned)
    if any(norm.startswith(prefix) for prefix in _INVALID_TITLE_PREFIXES):
        return False
    return any(ch.isalpha() for ch in cleaned)


def is_valid_metadata_author(author: str) -> bool:
    """Return True when a PDF metadata author looks like a real person name."""
    cleaned = author.strip()
    if not cleaned:
        return False

    norm = normalize_text(cleaned)
    if norm in _INVALID_AUTHOR_EXACT:
        return False
    if any(marker in norm for marker in _INSTITUTION_MARKERS):
        return False

    tokens = [tok for tok in re.split(r"[\s,;]+", cleaned) if tok]
    if len(tokens) < 2:
        return False
    return any(any(ch.isalpha() for ch in tok) for tok in tokens)


def _valid_year_from_text(text: str, max_year: int) -> int | None:
    for match in _YEAR_RE.finditer(text):
        candidate = int(match.group(1))
        if _MIN_VALID_YEAR <= candidate <= max_year:
            return candidate
    return None


def extract_year(
    first_page_text: str,
    metadata: Mapping[str, str | None] | None = None,
    *,
    current_year: int | None = None,
) -> int | None:
    """Extract publication year prioritizing headers/publication lines and creationDate."""
    max_year = (current_year if current_year is not None else date.today().year) + 1

    # Priority 1: explicit publication/header/footer lines
    for line in first_page_text.splitlines():
        if _PUBLICATION_LINE_RE.search(line):
            year = _valid_year_from_text(line, max_year)
            if year is not None:
                return year

    # Priority 2: PDF creationDate metadata (D:YYYY...)
    if metadata:
        creation_date = (metadata.get("creationDate") or "").strip()
        date_match = _PDF_DATE_RE.search(creation_date)
        if date_match:
            candidate = int(date_match.group(1))
            if _MIN_VALID_YEAR <= candidate <= max_year:
                return candidate

    # Priority 3: fallback to first valid year on the first page
    return _valid_year_from_text(first_page_text, max_year)


def _clean_keyword_token(token: str) -> str:
    cleaned = re.sub(r"\s+", " ", token).strip()
    cleaned = cleaned.strip(" ,;:–—-•|")
    if cleaned.endswith(".") and not _DOTTED_ACRONYM_RE.search(cleaned):
        cleaned = cleaned[:-1].strip()
    return cleaned


def is_valid_keyword(token: str) -> bool:
    """Return True when a keyword token looks like a concise academic term, not prose/boilerplate."""
    cleaned = _clean_keyword_token(token)
    if len(cleaned) < 2 or len(cleaned) > _MAX_KEYWORD_LENGTH:
        return False
    if not any(ch.isalpha() for ch in cleaned):
        return False
    if len(cleaned.split()) > _MAX_KEYWORD_WORDS:
        return False
    if "?" in cleaned or "!" in cleaned:
        return False
    if _KEYWORD_CITATION_RE.search(cleaned) or _KEYWORD_URL_OR_EMAIL_RE.search(cleaned):
        return False
    if _KEYWORD_SENTENCE_BREAK_RE.search(cleaned):
        return False

    norm = normalize_text(cleaned)
    if not norm or norm in STOPWORDS:
        return False
    if any(marker in norm for marker in _KEYWORD_BOILERPLATE_MARKERS):
        return False
    if any(norm.startswith(prefix) for prefix in _KEYWORD_PROSE_PREFIXES):
        return False
    return True


def _ends_keyword_list_line(line: str, captured: list[str]) -> bool:
    stripped = line.strip()
    if not stripped.endswith(".") or _DOTTED_ACRONYM_RE.search(stripped):
        return False
    return any(_KEYWORD_SPLIT_RE.search(item) for item in captured)


def extract_keywords(text: str) -> list[str]:
    """Extract multi-line keywords, preserving dotted acronyms and filtering stopwords/prose."""
    lines = text.splitlines()
    captured: list[str] = []
    collecting = False

    for line in lines:
        stripped = line.strip()
        if not collecting:
            match = _KEYWORDS_LABEL_RE.match(stripped)
            if match:
                collecting = True
                remainder = (match.group(1) or "").strip()
                if remainder:
                    captured.append(remainder)
                    if _ends_keyword_list_line(remainder, captured):
                        break
        else:
            if not stripped or _SECTION_BOUNDARY_RE.match(stripped) or len(captured) >= _MAX_KEYWORD_LINES:
                break
            captured.append(stripped)
            if _ends_keyword_list_line(stripped, captured):
                break

    if not captured:
        return []

    combined = " ".join(captured)
    inline_stop = _KEYWORD_INLINE_STOP_RE.search(combined)
    if inline_stop:
        combined = combined[: inline_stop.start() + 1]

    results: list[str] = []
    seen: set[str] = set()

    for raw_token in _KEYWORD_SPLIT_RE.split(combined):
        token = _clean_keyword_token(raw_token)
        if not is_valid_keyword(token):
            continue
        norm = normalize_text(token)
        if norm in seen:
            continue
        seen.add(norm)
        results.append(token)

    return results


def extract_abstract(text: str) -> str:
    """Extract Resumo/Abstract block until the next section header."""
    lines = text.splitlines()
    captured: list[str] = []
    collecting = False

    for line in lines:
        stripped = line.strip()
        if not collecting:
            match = _ABSTRACT_START_RE.match(stripped)
            if match:
                collecting = True
                first_part = match.group(1).strip()
                if first_part:
                    captured.append(first_part)
        else:
            if not stripped:
                if captured:
                    break
                continue
            if _ABSTRACT_STOP_RE.match(stripped):
                break
            captured.append(stripped)

    return re.sub(r"\s+", " ", " ".join(captured)).strip()
