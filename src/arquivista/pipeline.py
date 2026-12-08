"""Recursive PDF discovery, SQLite-cached processing pipeline, and cancellable worker."""

from __future__ import annotations

from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
import queue
import threading
from typing import Callable, Literal

from arquivista.cache import ArticleCache
from arquivista.extractor import extract_pdf_metadata
from arquivista.models import ArticleRecord

ProgressSource = Literal["cache", "disk", "error"]


@dataclass(frozen=True, slots=True)
class ProgressEvent:
    """Progress snapshot emitted after processing each PDF in a library."""

    current: int
    total: int
    arquivo: str
    caminho_relativo: str
    source: ProgressSource
    from_cache: int
    from_disk: int
    errors: int


@dataclass(frozen=True, slots=True)
class ProcessingResult:
    """Summary returned when library processing finishes or is cancelled."""

    records: list[ArticleRecord]
    total: int
    from_cache: int
    from_disk: int
    errors: int
    cancelled: bool


def discover_pdfs(root_folder: Path | str) -> list[tuple[Path, str]]:
    """Recursively find all PDF files under root_folder sorted by POSIX relative path."""
    root = Path(root_folder).resolve()
    discovered: list[tuple[Path, str]] = []
    for entry in root.rglob("*"):
        if entry.is_file() and entry.suffix.lower() == ".pdf":
            rel_posix = entry.relative_to(root).as_posix()
            discovered.append((entry, rel_posix))
    discovered.sort(key=lambda item: item[1].lower())
    return discovered


def process_library(
    root_folder: Path | str,
    *,
    cache_path: Path | str | None = None,
    force_reprocess: bool = False,
    max_pages: int = 3,
    progress_callback: Callable[[ProgressEvent], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> ProcessingResult:
    """Process all PDFs recursively with optional incremental SQLite cache and cancellation."""
    root = Path(root_folder)
    if not root.exists():
        raise FileNotFoundError(f"Pasta não encontrada: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Caminho não é uma pasta: {root}")

    discovered = discover_pdfs(root)
    total = len(discovered)
    records: list[ArticleRecord] = []
    from_cache = 0
    from_disk = 0
    errors = 0

    with ExitStack() as stack:
        cache: ArticleCache | None = (
            stack.enter_context(ArticleCache(cache_path)) if cache_path is not None else None
        )

        for index, (pdf_path, rel_posix) in enumerate(discovered, start=1):
            if cancel_event is not None and cancel_event.is_set():
                return ProcessingResult(
                    records=records,
                    total=total,
                    from_cache=from_cache,
                    from_disk=from_disk,
                    errors=errors,
                    cancelled=True,
                )

            try:
                stat = pdf_path.stat()
            except OSError as exc:
                record = ArticleRecord(
                    arquivo=pdf_path.name,
                    caminho_completo=str(pdf_path),
                    titulo="Erro na leitura",
                    autor="",
                    ano=None,
                    palavras_chave=(),
                    resumo="",
                    erro=str(exc),
                    caminho_relativo=rel_posix,
                )
                errors += 1
                source: ProgressSource = "error"
            else:
                cached = (
                    None
                    if (cache is None or force_reprocess)
                    else cache.get(
                        str(pdf_path),
                        stat.st_size,
                        stat.st_mtime_ns,
                        caminho_relativo=rel_posix,
                    )
                )
                if cached is not None:
                    record = cached
                    from_cache += 1
                    source = "cache"
                else:
                    record = extract_pdf_metadata(
                        pdf_path,
                        relative_path=rel_posix,
                        max_pages=max_pages,
                    )
                    if record.erro is None:
                        from_disk += 1
                        source = "disk"
                        if cache is not None:
                            cache.put(record, stat.st_size, stat.st_mtime_ns)
                    else:
                        errors += 1
                        source = "error"

            records.append(record)
            if progress_callback is not None:
                progress_callback(
                    ProgressEvent(
                        current=index,
                        total=total,
                        arquivo=pdf_path.name,
                        caminho_relativo=rel_posix,
                        source=source,
                        from_cache=from_cache,
                        from_disk=from_disk,
                        errors=errors,
                    )
                )

    return ProcessingResult(
        records=records,
        total=total,
        from_cache=from_cache,
        from_disk=from_disk,
        errors=errors,
        cancelled=False,
    )


class LibraryWorker:
    """Background thread worker that executes process_library and emits queue events."""

    def __init__(
        self,
        root_folder: Path | str,
        event_queue: queue.Queue,
        *,
        cache_path: Path | str | None = None,
        force_reprocess: bool = False,
        max_pages: int = 3,
    ) -> None:
        self._root_folder = root_folder
        self._queue = event_queue
        self._cache_path = cache_path
        self._force_reprocess = force_reprocess
        self._max_pages = max_pages
        self._cancel_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Start processing in a daemon background thread."""
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        try:
            result = process_library(
                self._root_folder,
                cache_path=self._cache_path,
                force_reprocess=self._force_reprocess,
                max_pages=self._max_pages,
                progress_callback=lambda event: self._queue.put(("progress", event)),
                cancel_event=self._cancel_event,
            )
            kind = "cancelled" if result.cancelled else "done"
            self._queue.put((kind, result))
        except Exception as exc:
            self._queue.put(("error", str(exc)))

    def cancel(self) -> None:
        """Request graceful cancellation before the next PDF is processed."""
        self._cancel_event.set()

    def join(self, timeout: float | None = None) -> None:
        """Wait for the worker thread to terminate."""
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    @property
    def is_running(self) -> bool:
        """Return True while the worker thread is alive."""
        return bool(self._thread is not None and self._thread.is_alive())
