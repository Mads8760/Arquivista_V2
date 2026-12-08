"""Local SQLite cache for extracted academic article metadata."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from arquivista.models import ArticleRecord

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS articles (
    caminho_completo TEXT PRIMARY KEY,
    size INTEGER NOT NULL,
    mtime_ns INTEGER NOT NULL,
    arquivo TEXT NOT NULL,
    caminho_relativo TEXT NOT NULL,
    titulo TEXT NOT NULL,
    autor TEXT NOT NULL,
    ano INTEGER,
    palavras_chave_json TEXT NOT NULL,
    resumo TEXT NOT NULL
)
"""


class ArticleCache:
    """SQLite-backed cache keyed by full file path, size, and mtime_ns."""

    def __init__(self, db_path: Path | str) -> None:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path))
        self._conn.execute(_CREATE_TABLE_SQL)
        self._conn.commit()

    def __enter__(self) -> ArticleCache:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._conn.close()

    def get(
        self,
        caminho_completo: str,
        size: int,
        mtime_ns: int,
        *,
        caminho_relativo: str | None = None,
    ) -> ArticleRecord | None:
        """Return a cached ArticleRecord when path, size, and mtime_ns match."""
        row = self._conn.execute(
            """
            SELECT arquivo, caminho_completo, titulo, autor, ano,
                   palavras_chave_json, resumo, caminho_relativo
            FROM articles
            WHERE caminho_completo = ? AND size = ? AND mtime_ns = ?
            """,
            (caminho_completo, size, mtime_ns),
        ).fetchone()
        if row is None:
            return None

        arquivo, full_path, titulo, autor, ano, kw_json, resumo, stored_rel = row
        keywords = tuple(json.loads(kw_json))
        rel_path = caminho_relativo if caminho_relativo is not None else stored_rel
        return ArticleRecord(
            arquivo=arquivo,
            caminho_completo=full_path,
            titulo=titulo,
            autor=autor,
            ano=int(ano) if ano is not None else None,
            palavras_chave=keywords,
            resumo=resumo,
            erro=None,
            caminho_relativo=rel_path,
        )

    def put(self, record: ArticleRecord, size: int, mtime_ns: int) -> None:
        """Insert or update a valid ArticleRecord in SQLite (skips error records)."""
        if record.erro is not None:
            return
        self._conn.execute(
            """
            INSERT OR REPLACE INTO articles (
                caminho_completo, size, mtime_ns, arquivo, caminho_relativo,
                titulo, autor, ano, palavras_chave_json, resumo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.caminho_completo,
                size,
                mtime_ns,
                record.arquivo,
                record.caminho_relativo or record.arquivo,
                record.titulo,
                record.autor,
                record.ano,
                json.dumps(list(record.palavras_chave), ensure_ascii=False),
                record.resumo,
            ),
        )
        self._conn.commit()

    def clear(self) -> None:
        """Remove all cached article entries."""
        self._conn.execute("DELETE FROM articles")
        self._conn.commit()
