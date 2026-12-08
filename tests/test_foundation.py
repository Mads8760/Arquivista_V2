"""Foundation tests for package metadata, resource paths, and synthetic PDF fixture."""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf
from PIL import Image


def test_package_exposes_version() -> None:
    import arquivista

    assert arquivista.__version__ == "2.0.0"


def test_get_base_dir_in_dev_mode() -> None:
    from arquivista.paths import get_base_dir

    base_dir = get_base_dir()
    assert isinstance(base_dir, Path)
    assert (base_dir / "assets").is_dir()
    assert (base_dir / "pyproject.toml").is_file()


def test_get_resource_path_finds_mascote_in_dev() -> None:
    from arquivista.paths import get_resource_path

    mascote_path = get_resource_path("assets/mascote.png")
    assert mascote_path == get_resource_path("assets", "mascote.png")
    assert mascote_path.is_file()
    with Image.open(mascote_path) as img:
        assert img.format == "PNG"
        assert img.size == (1024, 1024)


def test_get_resource_path_uses_meipass_when_frozen(monkeypatch, tmp_path: Path) -> None:
    from arquivista.paths import get_resource_path

    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    assert get_resource_path("assets/mascote.png") == tmp_path / "assets" / "mascote.png"
    assert get_resource_path("assets", "mascote.png") == tmp_path / "assets" / "mascote.png"


def test_make_academic_pdf_fixture_creates_readable_unicode_pdf(make_academic_pdf) -> None:
    pdf_path = make_academic_pdf(
        filename="unicode_academico.pdf",
        title="Análise de Bibliotecas Acadêmicas",
        authors=["João Pereira", "Mônica Andrade"],
        year=2024,
        keywords="Educação • Inteligência – Ação",
        abstract="Estudo sobre catalogação acadêmica em Português.",
        metadata={"title": "Meta Teste"},
    )

    assert pdf_path.is_file()
    with pymupdf.open(pdf_path) as doc:
        assert doc.metadata["title"] == "Meta Teste"
        page = doc[0]
        text = page.get_text("text")
        assert "Análise de Bibliotecas Acadêmicas" in text
        assert "João Pereira" in text
        assert "Mônica Andrade" in text
        assert "2024" in text
        assert "Educação • Inteligência – Ação" in text
        assert "Estudo sobre catalogação acadêmica em Português." in text

        font_sizes = {
            round(span["size"], 1)
            for block in page.get_text("dict")["blocks"]
            for line in block.get("lines", [])
            for span in line.get("spans", [])
            if span["text"].strip()
        }
        assert max(font_sizes) > min(font_sizes)
