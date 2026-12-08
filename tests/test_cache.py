"""Unit tests for recursive PDF discovery, relative paths, and SQLite ArticleCache."""

from __future__ import annotations

from pathlib import Path

from arquivista.models import ArticleRecord


def test_discover_pdfs_finds_nested_subfolders_case_insensitive_sorted(
    make_academic_pdf,
    tmp_path: Path,
) -> None:
    from arquivista.pipeline import discover_pdfs

    p_root = make_academic_pdf(filename="raiz.pdf", title="Na Raiz")
    p_sub1 = make_academic_pdf(filename="artigo_a.PDF", title="Em Subpasta 1", subdir="2024/educacao")
    p_sub2 = make_academic_pdf(filename="artigo_b.pdf", title="Em Subpasta 2", subdir="2025/sub/profundo")
    (tmp_path / "notas.txt").write_text("ignorar", encoding="utf-8")
    (tmp_path / "pasta_vazia").mkdir()

    discovered = discover_pdfs(tmp_path)
    assert discovered == [
        (p_sub1.resolve(), "2024/educacao/artigo_a.PDF"),
        (p_sub2.resolve(), "2025/sub/profundo/artigo_b.pdf"),
        (p_root.resolve(), "raiz.pdf"),
    ]
    assert all(abs_path.is_file() for abs_path, _ in discovered)


def test_extract_pdf_metadata_sets_relative_path(make_academic_pdf) -> None:
    from arquivista.extractor import extract_pdf_metadata

    pdf_path = make_academic_pdf(
        filename="artigo.pdf",
        title="Pesquisa em Subpasta",
        authors=["João da Silva"],
        subdir="2024/educacao",
    )

    default_record = extract_pdf_metadata(pdf_path)
    assert default_record.caminho_relativo == "artigo.pdf"

    rel_record = extract_pdf_metadata(pdf_path, relative_path="2024/educacao/artigo.pdf")
    assert rel_record.caminho_relativo == "2024/educacao/artigo.pdf"


def test_article_cache_roundtrip_persists_across_reopen(tmp_path: Path) -> None:
    from arquivista.cache import ArticleCache

    db_path = tmp_path / "cache_dir" / "arquivista.sqlite3"
    record_with_year = ArticleRecord(
        arquivo="artigo1.pdf",
        caminho_completo="/acervo/2024/artigo1.pdf",
        titulo="Educação e Bibliotecas",
        autor="João da Silva | Mônica Andrade",
        ano=2024,
        palavras_chave=("Educação", "U.S.A."),
        resumo="Resumo completo preservado.",
        erro=None,
        caminho_relativo="2024/artigo1.pdf",
    )
    record_without_year = ArticleRecord(
        arquivo="artigo2.pdf",
        caminho_completo="/acervo/artigo2.pdf",
        titulo="Sem Ano Definido",
        autor="Madelu Lopes",
        ano=None,
        palavras_chave=(),
        resumo="",
        erro=None,
        caminho_relativo="artigo2.pdf",
    )

    with ArticleCache(db_path) as cache:
        cache.put(record_with_year, size=1024, mtime_ns=1_700_000_000_000_000_000)
        cache.put(record_without_year, size=512, mtime_ns=1_700_000_000_000_000_123)

    with ArticleCache(db_path) as reopened:
        loaded1 = reopened.get(
            "/acervo/2024/artigo1.pdf",
            size=1024,
            mtime_ns=1_700_000_000_000_000_000,
        )
        assert loaded1 == record_with_year
        assert isinstance(loaded1.ano, int)
        assert loaded1.palavras_chave == ("Educação", "U.S.A.")

        loaded1_rel = reopened.get(
            "/acervo/2024/artigo1.pdf",
            size=1024,
            mtime_ns=1_700_000_000_000_000_000,
            caminho_relativo="artigo1.pdf",
        )
        assert loaded1_rel is not None
        assert loaded1_rel.caminho_relativo == "artigo1.pdf"

        loaded2 = reopened.get(
            "/acervo/artigo2.pdf",
            size=512,
            mtime_ns=1_700_000_000_000_000_123,
        )
        assert loaded2 == record_without_year
        assert loaded2.ano is None


def test_article_cache_invalidates_on_size_or_mtime_change(tmp_path: Path) -> None:
    from arquivista.cache import ArticleCache

    db_path = tmp_path / "cache.sqlite3"
    record = ArticleRecord(
        arquivo="doc.pdf",
        caminho_completo="/acervo/doc.pdf",
        titulo="Documento",
        autor="Autor Teste",
        ano=2023,
        palavras_chave=("Teste",),
        resumo="Resumo.",
        erro=None,
        caminho_relativo="doc.pdf",
    )

    with ArticleCache(db_path) as cache:
        cache.put(record, size=100, mtime_ns=1000)
        assert cache.get("/acervo/doc.pdf", size=100, mtime_ns=1000) == record
        assert cache.get("/acervo/doc.pdf", size=101, mtime_ns=1000) is None
        assert cache.get("/acervo/doc.pdf", size=100, mtime_ns=2000) is None


def test_article_cache_skips_error_records(tmp_path: Path) -> None:
    from arquivista.cache import ArticleCache

    db_path = tmp_path / "cache.sqlite3"
    broken = ArticleRecord(
        arquivo="quebrado.pdf",
        caminho_completo="/acervo/quebrado.pdf",
        titulo="Erro na leitura",
        autor="",
        ano=None,
        palavras_chave=(),
        resumo="",
        erro="PDF corrompido",
        caminho_relativo="quebrado.pdf",
    )

    with ArticleCache(db_path) as cache:
        cache.put(broken, size=50, mtime_ns=500)
        assert cache.get("/acervo/quebrado.pdf", size=50, mtime_ns=500) is None


def test_article_cache_clear_removes_all_entries(tmp_path: Path) -> None:
    from arquivista.cache import ArticleCache

    db_path = tmp_path / "cache.sqlite3"
    rec1 = ArticleRecord("a.pdf", "/a.pdf", "A", "Autor A", 2023, ("k1",), "r1", None, "a.pdf")
    rec2 = ArticleRecord("b.pdf", "/b.pdf", "B", "Autor B", 2024, ("k2",), "r2", None, "b.pdf")

    with ArticleCache(db_path) as cache:
        cache.put(rec1, size=10, mtime_ns=100)
        cache.put(rec2, size=20, mtime_ns=200)
        cache.clear()
        assert cache.get("/a.pdf", size=10, mtime_ns=100) is None
        assert cache.get("/b.pdf", size=20, mtime_ns=200) is None
