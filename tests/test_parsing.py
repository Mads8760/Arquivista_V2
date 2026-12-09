"""Unit tests for ArticleRecord, stopwords, and pure academic text parsers."""

from __future__ import annotations

import pytest


def test_normalize_text_removes_accents_and_lowercases() -> None:
    from arquivista.stopwords import normalize_text

    assert normalize_text("Educação Superior — Análise") == "educacao superior — analise"
    assert normalize_text("  João   &   Mônica  ") == "joao & monica"


def test_stopwords_is_clean_normalized_frozenset() -> None:
    from arquivista.stopwords import STOPWORDS, normalize_text

    assert isinstance(STOPWORDS, frozenset)
    assert len(STOPWORDS) >= 80
    assert all(word == normalize_text(word) for word in STOPWORDS)
    for expected in ("pesquisa", "research", "resumo", "abstract", "artigo", "de", "the"):
        assert expected in STOPWORDS


def test_article_record_stores_nullable_int_year_and_optional_error() -> None:
    from arquivista.models import ArticleRecord

    valid = ArticleRecord(
        arquivo="artigo.pdf",
        caminho_completo="/tmp/artigo.pdf",
        titulo="Título Real",
        autor="João da Silva",
        ano=2024,
        palavras_chave=("Educação", "Bibliotecas"),
        resumo="Resumo do estudo.",
    )
    assert valid.ano == 2024
    assert isinstance(valid.ano, int)
    assert valid.erro is None

    no_year = ArticleRecord(
        arquivo="sem_ano.pdf",
        caminho_completo="/tmp/sem_ano.pdf",
        titulo="Sem Ano",
        autor="Mônica Andrade",
        ano=None,
        palavras_chave=(),
        resumo="",
    )
    assert no_year.ano is None

    broken = ArticleRecord(
        arquivo="quebrado.pdf",
        caminho_completo="/tmp/quebrado.pdf",
        titulo="Erro na leitura",
        autor="",
        ano=None,
        palavras_chave=(),
        resumo="",
        erro="PDF corrompido",
    )
    assert broken.erro == "PDF corrompido"


@pytest.mark.parametrize(
    "bad_title",
    [
        "",
        "   ",
        "Untitled",
        "Microsoft Word - artigo_final.docx",
        "doc123.pdf",
        "ISSN 1413-2478",
        "10.1590/12345",
        "ab",
    ],
)
def test_is_valid_metadata_title_rejects_junk_and_headers(bad_title: str) -> None:
    from arquivista.parsing import is_valid_metadata_title

    assert is_valid_metadata_title(bad_title) is False


@pytest.mark.parametrize(
    "good_title",
    [
        "Análise de Bibliotecas Acadêmicas no Ensino Superior",
        "Machine Learning in Education: A Survey",
    ],
)
def test_is_valid_metadata_title_accepts_real_academic_titles(good_title: str) -> None:
    from arquivista.parsing import is_valid_metadata_title

    assert is_valid_metadata_title(good_title) is True


@pytest.mark.parametrize(
    "bad_author",
    [
        "",
        "   ",
        "samsung",
        "Windows User",
        "Administrator",
        "Usuário",
        "Microsoft Office User",
        "Adobe",
        "Universidade Estadual do Ceará",
        "Departamento de Educação",
    ],
)
def test_is_valid_metadata_author_rejects_device_software_and_institutions(bad_author: str) -> None:
    from arquivista.parsing import is_valid_metadata_author

    assert is_valid_metadata_author(bad_author) is False


@pytest.mark.parametrize(
    "good_author",
    [
        "Madelu Lopes",
        "João da Silva",
        "Mônica Andrade; André Luís",
    ],
)
def test_is_valid_metadata_author_accepts_real_unicode_names(good_author: str) -> None:
    from arquivista.parsing import is_valid_metadata_author

    assert is_valid_metadata_author(good_author) is True


def test_extract_year_prioritizes_publication_header_over_title_and_abstract_historical_dates() -> None:
    from arquivista.parsing import extract_year

    text = (
        "Revista Brasileira de Educação • ISSN 1413-2478 • v. 29, 2024\n"
        "Educação Brasileira 1964-1985: Memórias do Ensino\n"
        "Resumo: Este trabalho analisa dados coletados entre 1998 e 2020.\n"
    )
    year = extract_year(text, metadata={"creationDate": "D:20220101000000Z"}, current_year=2026)
    assert year == 2024
    assert isinstance(year, int)


def test_extract_year_uses_creation_date_over_abstract_historical_dates() -> None:
    from arquivista.parsing import extract_year

    text = (
        "Educação Superior no Brasil\n"
        "Resumo: Este estudo retoma reformas de 1998 no ensino básico.\n"
    )
    year = extract_year(text, metadata={"creationDate": "D:20230514120000Z"}, current_year=2026)
    assert year == 2023


def test_extract_year_falls_back_to_valid_body_year_without_header_or_metadata() -> None:
    from arquivista.parsing import extract_year

    text = "Análise Documental\nUm estudo de 2021 sobre catalogação.\n"
    assert extract_year(text, metadata=None, current_year=2026) == 2021


def test_extract_year_rejects_out_of_range_years_and_returns_none() -> None:
    from arquivista.parsing import extract_year

    text = "Documentos históricos de 1850 e projeções para 2099."
    assert extract_year(text, metadata={"creationDate": None}, current_year=2026) is None


def test_extract_keywords_multiline_unicode_separators_acronyms_and_stopwords() -> None:
    from arquivista.parsing import extract_keywords

    text = (
        "Resumo: Texto do resumo.\n"
        "Palavras-chave: Educação superior • Bibliotecas\n"
        "digitais – Pesquisa; Artigo; de; Ensino Superior.,\n"
        "educação superior; Ph.D. • U.S.A.\n"
        "Abstract\n"
        "This paper investigates digital libraries.\n"
    )
    assert extract_keywords(text) == [
        "Educação superior",
        "Bibliotecas digitais",
        "Ensino Superior",
        "Ph.D.",
        "U.S.A.",
    ]


def test_extract_keywords_english_label_and_missing_returns_empty() -> None:
    from arquivista.parsing import extract_keywords

    text = (
        "Abstract: Overview of methods.\n"
        "Keywords: Information retrieval, Academic libraries,\n"
        "Knowledge organization.\n\n"
        "1. Introduction\n"
        "Libraries have evolved.\n"
    )
    assert extract_keywords(text) == [
        "Information retrieval",
        "Academic libraries",
        "Knowledge organization",
    ]
    assert extract_keywords("Texto acadêmico sem seção de termos.") == []


@pytest.mark.parametrize(
    "good_kw",
    [
        "Educação Musical",
        "música popular brasileira",
        "Ensino de música na educação básica",
        "Ph.D.",
        "U.S.A.",
        "acoustic guitars",
    ],
)
def test_is_valid_keyword_accepts_legitimate_academic_terms(good_kw: str) -> None:
    from arquivista.parsing import is_valid_keyword

    assert is_valid_keyword(good_kw) is True


@pytest.mark.parametrize(
    "bad_kw",
    [
        "",
        "a",
        "pesquisa",
        "a discussion is developed about magnetic pickups",
        (
            "a set of bars and tone braces that have acoustic and structural purposes "
            "and that presented an evolution in form and complexity"
        ),
        "acoustics. 1. Introdu c~ao O violao e um instrumento musical [1]",
        "acustica. In this article there will be developed a discussion",
        "Copyright by Sociedade Brasileira de Fisica. Printed in Brazil",
        "https://doi.org/10.1590/12345",
        "contato@universidade.edu.br",
    ],
)
def test_is_valid_keyword_rejects_prose_sentences_citations_and_boilerplate(bad_kw: str) -> None:
    from arquivista.parsing import is_valid_keyword

    assert is_valid_keyword(bad_kw) is False


def test_extract_keywords_stops_before_prose_and_numbered_sections_without_blank_line() -> None:
    from arquivista.parsing import extract_keywords

    # Case 1: Keywords followed directly (no blank line) by body prose and numbered section with inline text
    text_no_blank = (
        "Keywords: acoustic guitars, acoustics.\n"
        "In this article there will be developed a discussion about some of the main aspects "
        "of the functioning of the acoustic guitars, a discussion is developed about magnetic pickups.\n"
        "1. Introdução O violão é um instrumento musical da família dos cordófonos [1].\n"
        "Copyright by Sociedade Brasileira de Física. Printed in Brazil.\n"
    )
    assert extract_keywords(text_no_blank) == ["acoustic guitars", "acoustics"]

    # Case 2: Same-line transition from keywords into body prose or numbered heading
    text_same_line = (
        "Palavras-chave: Violão, Acústica musical. "
        "1. Introdução O violão é um instrumento musical com seis cordas, "
        "com o contorno do corpo em formato de oito.\n"
    )
    assert extract_keywords(text_same_line) == ["Violão", "Acústica musical"]


def test_extract_abstract_captures_resumo_and_stops_at_keywords() -> None:
    from arquivista.parsing import extract_abstract

    text = (
        "Título Qualquer\n"
        "Resumo:\n"
        "Este estudo investiga métodos automatizados\n"
        "de catalogação em bibliotecas universitárias.\n"
        "Palavras-chave: Bibliotecas; Catalogação.\n"
    )
    assert (
        extract_abstract(text)
        == "Este estudo investiga métodos automatizados de catalogação em bibliotecas universitárias."
    )


def test_extract_abstract_captures_english_abstract_and_handles_missing() -> None:
    from arquivista.parsing import extract_abstract

    text = (
        "Abstract: We present a local tool for\n"
        "academic PDF analysis.\n"
        "1. Introduction\n"
        "Researchers read hundreds of papers.\n"
    )
    assert extract_abstract(text) == "We present a local tool for academic PDF analysis."
    assert extract_abstract("Artigo sem resumo explícito.") == ""
