"""Deterministic unit tests for Archie analytics: term frequency, co-occurrence, and suggestions."""

from __future__ import annotations

import ast
from pathlib import Path

from arquivista.models import ArticleRecord


def _rec(name: str, keywords: tuple[str, ...], *, erro: str | None = None) -> ArticleRecord:
    return ArticleRecord(
        arquivo=name,
        caminho_completo=f"/acervo/{name}",
        titulo=f"Título {name}",
        autor="Autor Teste",
        ano=2024,
        palavras_chave=keywords,
        resumo="",
        erro=erro,
        caminho_relativo=name,
    )


def test_count_term_frequencies_normalizes_accents_filters_stopwords_and_ignores_errors() -> None:
    from arquivista.analytics import count_term_frequencies

    records = [
        _rec("a.pdf", ("Educação", "Bibliotecas", "Pesquisa")),
        _rec("b.pdf", ("educacao", "artigo")),
        _rec("c.pdf", ("EDUCAÇÃO", "Catalogação")),
        _rec("broken.pdf", ("Ignorar", "Educação"), erro="PDF corrompido"),
    ]

    freqs = count_term_frequencies(records, top_n=10)
    # 1/1/1 tie between "Educação", "educacao", "EDUCAÇÃO" must pick "Educação"
    assert freqs == [
        ("Educação", 3),
        ("Bibliotecas", 1),
        ("Catalogação", 1),
    ]
    assert count_term_frequencies(records, top_n=2) == [
        ("Educação", 3),
        ("Bibliotecas", 1),
    ]


def test_count_term_frequencies_deduplicates_within_same_article() -> None:
    from arquivista.analytics import count_term_frequencies

    records = [_rec("unico.pdf", ("Educação", "educacao", "EDUCAÇÃO"))]
    assert count_term_frequencies(records) == [("Educação", 1)]


def test_analyze_cooccurrence_counts_unique_pairs_per_article_deterministically() -> None:
    from arquivista.analytics import analyze_cooccurrence

    records = [
        _rec("1.pdf", ("Educação", "educacao", "Bibliotecas", "IA")),
        _rec("2.pdf", ("Educação", "Bibliotecas")),
        _rec("3.pdf", ("Pesquisa", "IA")),
    ]

    pairs = analyze_cooccurrence(records, top_n=10)
    assert pairs == [
        (("Bibliotecas", "Educação"), 2),
        (("Bibliotecas", "IA"), 1),
        (("Educação", "IA"), 1),
    ]
    assert analyze_cooccurrence(records, top_n=1) == [(("Bibliotecas", "Educação"), 2)]


def test_suggest_research_topics_finds_gaps_emerging_and_deep_dives_without_starvation() -> None:
    from arquivista.analytics import ResearchSuggestion, suggest_research_topics

    # 5 frequent terms (count >= 2) with zero co-occurrence among them (10 potential gaps!)
    # plus 1 emerging term (count == 1)
    records = [
        _rec("1.pdf", ("Educação",)),
        _rec("2.pdf", ("Educação",)),
        _rec("3.pdf", ("Educação",)),
        _rec("4.pdf", ("IA",)),
        _rec("5.pdf", ("IA",)),
        _rec("6.pdf", ("IA",)),
        _rec("7.pdf", ("Bibliotecas",)),
        _rec("8.pdf", ("Bibliotecas",)),
        _rec("9.pdf", ("Catalogação",)),
        _rec("10.pdf", ("Catalogação",)),
        _rec("11.pdf", ("Preservação",)),
        _rec("12.pdf", ("Preservação",)),
        _rec("13.pdf", ("Acessibilidade",)),
    ]

    first = suggest_research_topics(records, max_suggestions=5)
    second = suggest_research_topics(records, max_suggestions=5)
    assert first == second
    assert len(first) == 5
    assert all(isinstance(item, ResearchSuggestion) for item in first)

    categories = {item.categoria for item in first}
    assert categories == {"lacuna", "emergente", "aprofundamento"}

    # Gap suggestions must only pair frequent terms (never count == 1 "Acessibilidade")
    gap_suggestions = [item for item in first if item.categoria == "lacuna"]
    assert gap_suggestions[0].termos == ("Educação", "IA")
    assert all("Acessibilidade" not in item.termos for item in gap_suggestions)

    emerging = [item for item in first if item.categoria == "emergente"]
    assert emerging[0].termos == ("Acessibilidade",)

    deep_dives = [item for item in first if item.categoria == "aprofundamento"]
    assert deep_dives[0].termos == ("Educação",)
    assert "3 artigos" in deep_dives[0].mensagem

    assert suggest_research_topics(records, max_suggestions=0) == []

    # Co-occurring pair (>= 2) must be excluded from gap suggestions, and singular '1 artigo' wording
    co_records = [
        _rec("c1.pdf", ("Educação", "Bibliotecas")),
        _rec("c2.pdf", ("Educação", "Bibliotecas")),
        _rec("c3.pdf", ("IA",)),
        _rec("c4.pdf", ("IA",)),
    ]
    co_suggestions = suggest_research_topics(co_records, max_suggestions=5)
    co_gaps = [item.termos for item in co_suggestions if item.categoria == "lacuna"]
    assert ("Bibliotecas", "Educação") not in co_gaps
    assert ("Bibliotecas", "IA") in co_gaps or ("Educação", "IA") in co_gaps

    single_record = [_rec("s1.pdf", ("Acessibilidade",))]
    single_suggestions = suggest_research_topics(single_record, max_suggestions=5)
    single_deep = [item for item in single_suggestions if item.categoria == "aprofundamento"]
    assert len(single_deep) == 1
    assert "1 artigo)" in single_deep[0].mensagem


def test_analytics_functions_handle_empty_library_and_have_no_ui_imports() -> None:
    import arquivista.analytics as analytics_mod
    from arquivista.analytics import (
        analyze_cooccurrence,
        count_term_frequencies,
        suggest_research_topics,
    )

    assert count_term_frequencies([]) == []
    assert analyze_cooccurrence([]) == []
    assert suggest_research_topics([]) == []

    keywordless = [_rec("vazio.pdf", ())]
    assert count_term_frequencies(keywordless) == []
    assert analyze_cooccurrence(keywordless) == []
    assert suggest_research_topics(keywordless) == []

    # Static AST check: analytics.py must not import GUI or plotting frameworks
    forbidden = {"tkinter", "customtkinter", "matplotlib"}
    source = Path(analytics_mod.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in forbidden
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in forbidden


def test_analytics_filters_sentence_like_cached_keywords_in_frequencies_cooccurrence_and_suggestions() -> None:
    from arquivista.analytics import (
        analyze_cooccurrence,
        count_term_frequencies,
        suggest_research_topics,
    )

    polluted_1 = "a discussion is developed about magnetic pickups"
    polluted_2 = (
        "a set of bars and tone braces that have acoustic and structural purposes "
        "and that presented an evolution in form. Finally"
    )
    polluted_3 = "Copyright by Sociedade Brasileira de Fisica. Printed in Brazil"

    records = [
        _rec("1.pdf", ("Educação Musical", "Flauta doce", polluted_1, polluted_2, polluted_3)),
        _rec("2.pdf", ("Educação Musical", "Flauta doce", polluted_1, polluted_2)),
    ]

    freqs = count_term_frequencies(records, top_n=10)
    assert freqs == [("Educação Musical", 2), ("Flauta doce", 2)]

    pairs = analyze_cooccurrence(records, top_n=10)
    assert pairs == [(("Educação Musical", "Flauta doce"), 2)]

    suggestions = suggest_research_topics(records, max_suggestions=5)
    for item in suggestions:
        assert polluted_1 not in item.termos
        assert polluted_2 not in item.termos
        assert polluted_3 not in item.termos
