"""Tests for cached recursive library processing and cancellable LibraryWorker."""

from __future__ import annotations

import os
import queue
import threading
from dataclasses import replace
from pathlib import Path

import pymupdf


def _drain_queue(event_queue: queue.Queue) -> list[tuple]:
    events: list[tuple] = []
    while True:
        try:
            events.append(event_queue.get_nowait())
        except queue.Empty:
            break
    return events


def test_process_library_uses_cache_without_reopening_unchanged_pdfs(
    make_academic_pdf,
    tmp_path: Path,
    monkeypatch,
) -> None:
    import arquivista.pipeline as pipeline_mod
    from arquivista.pipeline import process_library

    bib_dir = tmp_path / "bib"
    make_academic_pdf(filename="a.pdf", title="Artigo A", authors=["João Silva"], year=2024, subdir="bib/2024")
    make_academic_pdf(filename="b.pdf", title="Artigo B", authors=["Mônica Costa"], year=2025, subdir="bib/2025/sub")
    cache_db = tmp_path / "cache.sqlite3"

    real_extract = pipeline_mod.extract_pdf_metadata
    extract_calls: list[Path] = []

    def spy_extract(pdf_path, **kwargs):
        extract_calls.append(Path(pdf_path))
        return real_extract(pdf_path, **kwargs)

    monkeypatch.setattr(pipeline_mod, "extract_pdf_metadata", spy_extract)

    first = process_library(bib_dir, cache_path=cache_db)
    assert first.total == 2
    assert first.from_disk == 2
    assert first.from_cache == 0
    assert first.errors == 0
    assert first.cancelled is False
    assert [r.caminho_relativo for r in first.records] == ["2024/a.pdf", "2025/sub/b.pdf"]
    assert len(extract_calls) == 2

    extract_calls.clear()
    second = process_library(bib_dir, cache_path=cache_db)
    assert second.total == 2
    assert second.from_cache == 2
    assert second.from_disk == 0
    assert second.errors == 0
    assert second.cancelled is False
    assert extract_calls == []
    assert second.records == first.records


def test_process_library_reprocesses_only_modified_and_new_pdfs(
    make_academic_pdf,
    tmp_path: Path,
    monkeypatch,
) -> None:
    import arquivista.pipeline as pipeline_mod
    from arquivista.pipeline import process_library

    bib_dir = tmp_path / "bib"
    pdf_a = make_academic_pdf(filename="a.pdf", title="Artigo A", authors=["João Silva"], year=2024, subdir="bib")
    make_academic_pdf(filename="b.pdf", title="Artigo B", authors=["Mônica Costa"], year=2024, subdir="bib")
    cache_db = tmp_path / "cache.sqlite3"

    first = process_library(bib_dir, cache_path=cache_db)
    assert first.from_disk == 2

    # Touch mtime_ns on a.pdf and add c.pdf in a new subfolder
    st = pdf_a.stat()
    os.utime(pdf_a, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
    pdf_c = make_academic_pdf(filename="c.pdf", title="Artigo C", authors=["André Luís"], year=2025, subdir="bib/novos")

    real_extract = pipeline_mod.extract_pdf_metadata
    extracted_paths: list[Path] = []

    def spy_extract(pdf_path, **kwargs):
        extracted_paths.append(Path(pdf_path).resolve())
        return real_extract(pdf_path, **kwargs)

    monkeypatch.setattr(pipeline_mod, "extract_pdf_metadata", spy_extract)

    second = process_library(bib_dir, cache_path=cache_db)
    assert second.total == 3
    assert second.from_cache == 1
    assert second.from_disk == 2
    assert second.errors == 0
    assert extracted_paths == [pdf_a.resolve(), pdf_c.resolve()]


def test_process_library_force_reprocess_ignores_cache_and_updates_sqlite(
    make_academic_pdf,
    tmp_path: Path,
    monkeypatch,
) -> None:
    import arquivista.pipeline as pipeline_mod
    from arquivista.pipeline import process_library

    bib_main = tmp_path / "bib_principal"
    bib_other = tmp_path / "bib_outra"
    make_academic_pdf(filename="a.pdf", title="Título Original A", authors=["João Silva"], subdir="bib_principal")
    make_academic_pdf(filename="b.pdf", title="Título Original B", authors=["Maria Souza"], subdir="bib_principal")
    make_academic_pdf(filename="outro.pdf", title="Outra Biblioteca", authors=["César Moura"], subdir="bib_outra")
    cache_db = tmp_path / "shared_cache.sqlite3"

    # Populate shared SQLite cache with both folders
    assert process_library(bib_main, cache_path=cache_db).from_disk == 2
    assert process_library(bib_other, cache_path=cache_db).from_disk == 1

    # Force reprocess bib_principal with spy returning updated titles (same file size/mtime_ns)
    real_extract = pipeline_mod.extract_pdf_metadata
    forced_calls: list[str] = []

    def spy_updated_extract(pdf_path, **kwargs):
        forced_calls.append(Path(pdf_path).name)
        rec = real_extract(pdf_path, **kwargs)
        return replace(rec, titulo=f"{rec.titulo} [v2]")

    monkeypatch.setattr(pipeline_mod, "extract_pdf_metadata", spy_updated_extract)
    forced = process_library(bib_main, cache_path=cache_db, force_reprocess=True)
    assert forced.from_disk == 2
    assert forced.from_cache == 0
    assert forced_calls == ["a.pdf", "b.pdf"]
    assert all(r.titulo.endswith("[v2]") for r in forced.records)

    # Restore spy to fail if any disk read occurs on subsequent cached runs
    def forbid_extract(pdf_path, **kwargs):
        raise AssertionError(f"Unexpected disk extraction for cached file: {pdf_path}")

    monkeypatch.setattr(pipeline_mod, "extract_pdf_metadata", forbid_extract)

    reloaded_main = process_library(bib_main, cache_path=cache_db)
    assert reloaded_main.from_cache == 2
    assert reloaded_main.from_disk == 0
    assert all(r.titulo.endswith("[v2]") for r in reloaded_main.records)

    # Entries from bib_outra in the same SQLite DB must remain intact
    reloaded_other = process_library(bib_other, cache_path=cache_db)
    assert reloaded_other.from_cache == 1
    assert reloaded_other.from_disk == 0
    assert reloaded_other.records[0].titulo == "Outra Biblioteca"


def test_process_library_handles_corrupted_encrypted_and_missing_stat_pdfs_resiliently(
    make_academic_pdf,
    tmp_path: Path,
) -> None:
    from arquivista.pipeline import ProgressEvent, process_library

    bib_dir = tmp_path / "bib"
    make_academic_pdf(filename="1_valido.pdf", title="Artigo Válido", authors=["João Silva"], subdir="bib")
    (bib_dir / "2_corrompido.pdf").write_bytes(b"lixo nao e pdf")

    encrypted_path = bib_dir / "3_criptografado.pdf"
    enc_doc = pymupdf.open()
    try:
        page = enc_doc.new_page()
        page.insert_htmlbox(pymupdf.Rect(50, 50, 500, 700), "<p>Texto secreto</p>")
        enc_doc.save(
            encrypted_path,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw="segredo",
            owner_pw="dono",
        )
    finally:
        enc_doc.close()

    vanishing_path = make_academic_pdf(filename="4_desaparece.pdf", title="Vai Sumir", subdir="bib")

    events: list[ProgressEvent] = []

    def on_progress(ev: ProgressEvent) -> None:
        events.append(ev)
        if ev.arquivo == "1_valido.pdf" and vanishing_path.exists():
            vanishing_path.unlink()

    result = process_library(bib_dir, cache_path=tmp_path / "cache.sqlite3", progress_callback=on_progress)
    assert result.total == 4
    assert result.from_disk == 1
    assert result.from_cache == 0
    assert result.errors == 3
    assert result.cancelled is False
    assert [ev.source for ev in events] == ["disk", "error", "error", "error"]
    assert result.records[2].erro == "PDF protegido por senha"
    assert result.records[3].erro is not None


def test_library_worker_runs_in_thread_emits_progress_and_done(
    make_academic_pdf,
    tmp_path: Path,
) -> None:
    from arquivista.pipeline import LibraryWorker, ProcessingResult, ProgressEvent

    bib_dir = tmp_path / "bib"
    make_academic_pdf(filename="a.pdf", title="Artigo A", authors=["João Silva"], subdir="bib/sub")
    make_academic_pdf(filename="b.pdf", title="Artigo B", authors=["Mônica Costa"], subdir="bib")
    cache_db = tmp_path / "worker_cache.sqlite3"

    # Run 1: from disk inside worker thread
    q1: queue.Queue = queue.Queue()
    worker1 = LibraryWorker(bib_dir, q1, cache_path=cache_db)
    worker1.start()
    worker1.join(timeout=5.0)
    assert not worker1.is_running

    events1 = _drain_queue(q1)
    progress1 = [payload for kind, payload in events1 if kind == "progress"]
    assert len(progress1) == 2
    assert all(isinstance(ev, ProgressEvent) for ev in progress1)
    assert [ev.current for ev in progress1] == [1, 2]
    assert [ev.source for ev in progress1] == ["disk", "disk"]
    assert events1[-1][0] == "done"
    done_result1 = events1[-1][1]
    assert isinstance(done_result1, ProcessingResult)
    assert done_result1.from_disk == 2
    assert done_result1.from_cache == 0

    # Run 2: from SQLite cache inside a brand new worker thread (verifies SQLite thread-safety)
    q2: queue.Queue = queue.Queue()
    worker2 = LibraryWorker(bib_dir, q2, cache_path=cache_db)
    worker2.start()
    worker2.join(timeout=5.0)
    assert not worker2.is_running

    events2 = _drain_queue(q2)
    progress2 = [payload for kind, payload in events2 if kind == "progress"]
    assert [ev.source for ev in progress2] == ["cache", "cache"]
    assert events2[-1][0] == "done"
    assert events2[-1][1].from_cache == 2
    assert events2[-1][1].from_disk == 0


def test_library_worker_supports_graceful_cancellation_and_invalid_folder_errors(
    make_academic_pdf,
    tmp_path: Path,
    monkeypatch,
) -> None:
    import arquivista.pipeline as pipeline_mod
    from arquivista.pipeline import LibraryWorker

    bib_dir = tmp_path / "bib_cancel"
    for i in range(1, 5):
        make_academic_pdf(filename=f"doc_{i}.pdf", title=f"Documento {i}", subdir="bib_cancel")

    real_extract = pipeline_mod.extract_pdf_metadata
    first_extracted = threading.Event()
    allow_continue = threading.Event()
    call_count = 0

    def barrier_extract(pdf_path, **kwargs):
        nonlocal call_count
        call_count += 1
        rec = real_extract(pdf_path, **kwargs)
        if call_count == 1:
            first_extracted.set()
            allow_continue.wait(timeout=5.0)
        return rec

    monkeypatch.setattr(pipeline_mod, "extract_pdf_metadata", barrier_extract)

    q_cancel: queue.Queue = queue.Queue()
    worker = LibraryWorker(bib_dir, q_cancel, cache_path=tmp_path / "cancel_cache.sqlite3")
    worker.start()

    assert first_extracted.wait(timeout=5.0)
    worker.cancel()
    allow_continue.set()
    worker.join(timeout=5.0)
    assert not worker.is_running

    events = _drain_queue(q_cancel)
    assert events[-1][0] == "cancelled"
    cancelled_result = events[-1][1]
    assert cancelled_result.cancelled is True
    assert len(cancelled_result.records) == 1
    assert call_count == 1

    # Invalid folders: missing directory (FileNotFoundError) and regular file (NotADirectoryError)
    q_missing: queue.Queue = queue.Queue()
    w_missing = LibraryWorker(tmp_path / "nao_existe", q_missing)
    w_missing.start()
    w_missing.join(timeout=5.0)
    missing_events = _drain_queue(q_missing)
    assert len(missing_events) == 1 and missing_events[0][0] == "error"

    regular_file = tmp_path / "arquivo_comum.txt"
    regular_file.write_text("nao sou pasta", encoding="utf-8")
    q_not_dir: queue.Queue = queue.Queue()
    w_not_dir = LibraryWorker(regular_file, q_not_dir)
    w_not_dir.start()
    w_not_dir.join(timeout=5.0)
    not_dir_events = _drain_queue(q_not_dir)
    assert len(not_dir_events) == 1 and not_dir_events[0][0] == "error"
