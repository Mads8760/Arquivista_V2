"""Data models for extracted academic article records."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ArticleRecord:
    """Structured metadata extracted from a single academic PDF."""

    arquivo: str
    caminho_completo: str
    titulo: str
    autor: str
    ano: int | None
    palavras_chave: tuple[str, ...]
    resumo: str
    erro: str | None = None
    caminho_relativo: str = ""
