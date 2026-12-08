"""Unicode normalization and curated PT/EN academic stopwords."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Remove diacritics, lowercase, and collapse internal whitespace."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _WHITESPACE_RE.sub(" ", without_accents).strip().lower()


_RAW_STOPWORDS: tuple[str, ...] = (
    # Portuguese grammatical stopwords
    "a", "o", "as", "os", "um", "uma", "uns", "umas",
    "e", "ou", "mas", "por", "para", "com", "sem", "sob", "sobre", "entre",
    "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas",
    "ao", "aos", "se", "que", "quem", "onde", "quando", "como",
    "qual", "quais", "este", "esta", "estes", "estas", "esse", "essa", "esses", "essas",
    "aquele", "aquela", "aqueles", "aquelas", "isso", "isto", "aquilo",
    "mais", "menos", "muito", "pouco", "todo", "toda", "todos", "todas",
    "outro", "outra", "outros", "outras", "mesmo", "mesma", "tambem", "ainda",
    # English grammatical stopwords
    "the", "an", "and", "or", "but", "for", "with", "without", "of", "in", "on", "at",
    "to", "from", "by", "as", "is", "are", "was", "were", "be", "been", "this", "that",
    "these", "those", "it", "its", "into", "about", "between", "through", "during",
    # Generic academic structural terms (PT/EN)
    "artigo", "article", "paper", "manuscrito", "manuscript",
    "pesquisa", "research", "estudo", "study", "trabalho", "work",
    "resumo", "abstract", "introducao", "introduction", "conclusao", "conclusion",
    "referencias", "references", "bibliografia", "bibliography",
    "palavras-chave", "palavra-chave", "keywords", "keyword", "key-words", "termos-chave",
    "metodologia", "methodology", "metodo", "method", "resultados", "results",
    "discussao", "discussion", "analise", "analysis", "dados", "data",
    "tabela", "table", "figura", "figure", "capitulo", "chapter", "secao", "section",
    "pagina", "page", "revista", "journal", "periodico", "volume", "numero",
    "autores", "authors", "autor", "author", "universidade", "university",
    "faculdade", "faculty", "departamento", "department", "instituto", "institute",
    "doi", "issn", "copyright", "open access", "acesso aberto",
)

STOPWORDS: frozenset[str] = frozenset(normalize_text(word) for word in _RAW_STOPWORDS)
