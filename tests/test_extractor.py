"""Integration tests for PyMuPDF layout extraction and resilient folder processing."""

from __future__ import annotations

import ast
from pathlib import Path

import pymupdf
import pytest


def test_extract_pdf_metadata_ignores_journal_header_word_junk_and_joins_multiline_title(
    make_academic_pdf,
) -> None:
    from arquivista.extractor import extract_pdf_metadata

    pdf_path = make_academic_pdf(
        filename="header_e_titulo_duas_linhas.pdf",
        header_text="Revista Brasileira de Educação • ISSN 1413-2478 • v. 29, 2024",
        title="Análise de Bibliotecas Acadêmicas\nno Ensino Superior",
        authors=["João da Silva"],
        year=None,
        abstract="Este estudo analisa acervos publicados desde 1998.",
        metadata={"title": "Microsoft Word - rascunho.docx"},
    )

    record = extract_pdf_metadata(pdf_path)
    assert record.erro is None
    assert record.arquivo == "header_e_titulo_duas_linhas.pdf"
    assert record.caminho_completo == str(pdf_path)
    assert record.titulo == "Análise de Bibliotecas Acadêmicas no Ensino Superior"
    assert record.ano == 2024
    assert isinstance(record.ano, int)


@pytest.mark.parametrize("dirty_author", ["samsung", "Windows User"])
def test_extract_pdf_metadata_handles_accented_authors_dirty_metadata_footnotes_and_skips_institutions(
    make_academic_pdf,
    dirty_author: str,
) -> None:
    from arquivista.extractor import extract_pdf_metadata

    pdf_path = make_academic_pdf(
        filename=f"autores_{dirty_author.replace(' ', '_').lower()}.pdf",
        title="Políticas de Leitura em Universidades Públicas",
        authors=["João da Silva1", "Mônica Andrade2", "André Luís", "César Moura"],
        institution_lines=[
            "joao@uece.br",
            "Universidade Estadual do Ceará — Departamento de Educação",
            "Faculdade de Letras — Campus Itaperi",
        ],
        year=2024,
        metadata={"author": dirty_author},
    )

    record = extract_pdf_metadata(pdf_path)
    assert record.erro is None
    assert record.autor == "João da Silva | Mônica Andrade | André Luís | César Moura"
    assert "Universidade" not in record.autor
    assert "Departamento" not in record.autor
    assert "Faculdade" not in record.autor
    assert "@" not in record.autor


def test_extract_pdf_metadata_extracts_multiline_keywords_and_abstract_from_page_two(
    make_academic_pdf,
) -> None:
    from arquivista.extractor import extract_pdf_metadata

    pdf_path = make_academic_pdf(
        filename="multipage_keywords.pdf",
        title="Bibliotecas Digitais e Preservação",
        authors=["Madelu Lopes"],
        year=2025,
        abstract="Investigação sobre catalogação de periódicos acadêmicos.",
        keywords=None,
        extra_pages=[
            "Palavras-chave: Educação superior • Bibliotecas\ndigitais – U.S.A. – Pesquisa.\nAbstract\nSummary text.",
            "Página 3 com corpo extenso do artigo.",
            "Página 4 com metodologia detalhada.",
            "Página 5 com referências bibliográficas.",
        ],
    )

    record = extract_pdf_metadata(pdf_path)
    assert record.erro is None
    assert record.resumo == "Investigação sobre catalogação de periódicos acadêmicos."
    assert record.palavras_chave == ("Educação superior", "Bibliotecas digitais", "U.S.A.")


def test_extract_pdf_metadata_stops_early_and_respects_max_pages(
    make_academic_pdf,
    monkeypatch,
) -> None:
    from arquivista.extractor import extract_pdf_metadata

    real_open = pymupdf.open
    pages_read: list[int] = []

    class _SpyPage:
        def __init__(self, page, index: int) -> None:
            self._page = page
            self._index = index

        def get_text(self, *args, **kwargs):
            if self._index not in pages_read:
                pages_read.append(self._index)
            return self._page.get_text(*args, **kwargs)

        def __getattr__(self, name: str):
            return getattr(self._page, name)

    class _SpyDoc:
        def __init__(self, doc) -> None:
            self._doc = doc

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            self._doc.close()
            return False

        def __len__(self) -> int:
            return len(self._doc)

        def __getitem__(self, index: int):
            return _SpyPage(self._doc[index], index)

        def __getattr__(self, name: str):
            return getattr(self._doc, name)

    monkeypatch.setattr(pymupdf, "open", lambda *args, **kwargs: _SpyDoc(real_open(*args, **kwargs)))

    # Scenario A: early stop on page 0 when both abstract and keywords are already present
    early_pdf = make_academic_pdf(
        filename="early_stop.pdf",
        title="Leitura Eficiente de Metadados",
        authors=["Ana Carolina"],
        year=2024,
        abstract="Resumo completo já na primeira página.",
        keywords="Metadados; Eficiência",
        extra_pages=[
            "Página 2 sem necessidade de leitura.",
            "Página 3.",
            "Página 4.",
            "Palavras-chave: Termo Falso Tardio",
            "Página 6.",
        ],
    )
    pages_read.clear()
    early_record = extract_pdf_metadata(early_pdf, max_pages=3)
    assert early_record.resumo == "Resumo completo já na primeira página."
    assert early_record.palavras_chave == ("Metadados", "Eficiência")
    assert pages_read == [0]

    # Scenario B: max_pages=2 stops before page 3/4 where late keywords appear
    late_pdf = make_academic_pdf(
        filename="late_keywords.pdf",
        title="Artigo Sem Palavras-Chave Iniciais",
        authors=["Carlos Eduardo"],
        year=2023,
        abstract="Resumo na primeira página apenas.",
        keywords=None,
        extra_pages=[
            "Página 2 apenas com introdução.",
            "Página 3 apenas com desenvolvimento.",
            "Palavras-chave: Termo Tardio",
            "Página 5.",
            "Página 6.",
        ],
    )
    pages_read.clear()
    late_record = extract_pdf_metadata(late_pdf, max_pages=2)
    assert late_record.palavras_chave == ()
    assert pages_read == [0, 1]


def test_extract_pdf_metadata_prefers_valid_pdf_metadata_title_and_author(
    make_academic_pdf,
) -> None:
    from arquivista.extractor import extract_pdf_metadata

    pdf_path = make_academic_pdf(
        filename="clean_metadata.pdf",
        title="Título Alternativo no Layout",
        authors=["Outro Autor"],
        year=2024,
        metadata={"title": "Educação Inclusiva Digital", "author": "Madelu Lopes"},
    )

    record = extract_pdf_metadata(pdf_path)
    assert record.erro is None
    assert record.titulo == "Educação Inclusiva Digital"
    assert record.autor == "Madelu Lopes"


@pytest.mark.parametrize("payload", [b"not a valid pdf", b""])
def test_extract_pdf_metadata_handles_corrupted_and_empty_pdf_gracefully(
    tmp_path: Path,
    payload: bytes,
) -> None:
    from arquivista.extractor import extract_pdf_metadata

    broken_pdf = tmp_path / f"quebrado_{len(payload)}.pdf"
    broken_pdf.write_bytes(payload)

    record = extract_pdf_metadata(broken_pdf)
    assert record.erro is not None and len(record.erro) > 0
    assert record.arquivo == broken_pdf.name
    assert record.caminho_completo == str(broken_pdf)
    assert record.ano is None
    assert record.palavras_chave == ()


def test_extract_folder_processes_valid_and_corrupted_pdfs_with_progress_and_no_sleep(
    make_academic_pdf,
    tmp_path: Path,
) -> None:
    from arquivista.extractor import extract_folder
    import arquivista.extractor as extractor_module

    make_academic_pdf(filename="a_primeiro.pdf", title="Primeiro Estudo", authors=["João Silva"], year=2023)
    make_academic_pdf(filename="b_segundo.pdf", title="Segundo Estudo", authors=["Maria Souza"], year=2024)
    (tmp_path / "c_corrompido.pdf").write_bytes(b"corrupted pdf bytes")
    (tmp_path / "notas.txt").write_text("ignorar este arquivo", encoding="utf-8")

    progress_events: list[tuple[int, int, str]] = []
    records = extract_folder(
        tmp_path,
        progress_callback=lambda cur, total, name: progress_events.append((cur, total, name)),
    )

    assert len(records) == 3
    assert [r.arquivo for r in records] == ["a_primeiro.pdf", "b_segundo.pdf", "c_corrompido.pdf"]
    assert sum(1 for r in records if r.erro is None) == 2
    assert sum(1 for r in records if r.erro is not None) == 1
    assert progress_events == [
        (1, 3, "a_primeiro.pdf"),
        (2, 3, "b_segundo.pdf"),
        (3, 3, "c_corrompido.pdf"),
    ]

    # Static AST check: no deprecated `fitz` import and no artificial `sleep` call
    source = Path(extractor_module.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(alias.name != "fitz" for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "fitz"
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                assert func.attr != "sleep"
            elif isinstance(func, ast.Name):
                assert func.id != "sleep"
