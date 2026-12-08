"""Headless GUI lifecycle helpers: user cache path, debounce, queue drain, and clean shutdown."""

from __future__ import annotations

from pathlib import Path
import queue
from typing import Any, Callable, Iterable

from arquivista.pipeline import ProcessingResult, ProgressEvent


def default_cache_path(home: Path | None = None) -> Path:
    """Return a writable per-user SQLite cache path (safe for frozen PyInstaller apps)."""
    base = home if home is not None else Path.home()
    return base / ".agente_arquivista" / "cache.sqlite3"


class DebounceScheduler:
    """Debounces rapid UI callbacks (e.g., keystrokes) using injected schedule/cancel hooks."""

    def __init__(
        self,
        schedule_fn: Callable[[int, Callable[[], None]], Any],
        cancel_fn: Callable[[Any], None],
        *,
        delay_ms: int = 250,
    ) -> None:
        self._schedule = schedule_fn
        self._cancel = cancel_fn
        self._delay_ms = delay_ms
        self._pending_handle: Any | None = None

    def trigger(self, callback: Callable[[], None]) -> None:
        """Cancel any pending callback and schedule a new one after delay_ms."""
        self.cancel()

        def _wrapped() -> None:
            self._pending_handle = None
            callback()

        self._pending_handle = self._schedule(self._delay_ms, _wrapped)

    def cancel(self) -> None:
        """Cancel any pending scheduled callback (idempotent)."""
        if self._pending_handle is not None:
            handle = self._pending_handle
            self._pending_handle = None
            try:
                self._cancel(handle)
            except Exception:
                pass


def drain_worker_queue(
    event_queue: queue.Queue,
    *,
    on_progress: Callable[[ProgressEvent], None] | None = None,
    on_done: Callable[[ProcessingResult], None] | None = None,
    on_cancelled: Callable[[ProcessingResult], None] | None = None,
    on_error: Callable[[str], None] | None = None,
) -> bool:
    """Drain all pending LibraryWorker events; return True when a terminal event occurred."""
    finished = False
    while True:
        try:
            kind, payload = event_queue.get_nowait()
        except queue.Empty:
            break

        if kind == "progress":
            if on_progress is not None:
                on_progress(payload)
        elif kind == "done":
            finished = True
            if on_done is not None:
                on_done(payload)
        elif kind == "cancelled":
            finished = True
            if on_cancelled is not None:
                on_cancelled(payload)
        elif kind == "error":
            finished = True
            if on_error is not None:
                on_error(payload)

    return finished


def shutdown_app_resources(
    *,
    cancel_timer: Callable[[Any], None],
    timer_ids: Iterable[Any] = (),
    debouncers: Iterable[DebounceScheduler] = (),
    worker: Any | None = None,
    figure: Any | None = None,
    close_figure: Callable[[Any], None] | None = None,
    join_timeout: float = 1.0,
) -> None:
    """Cleanly cancel debouncers/timers, stop any active worker thread, and release figure."""
    for debouncer in debouncers:
        debouncer.cancel()

    for timer_id in timer_ids:
        if timer_id is not None:
            try:
                cancel_timer(timer_id)
            except Exception:
                pass

    if worker is not None and getattr(worker, "is_running", False):
        worker.cancel()
        worker.join(timeout=join_timeout)

    if figure is not None:
        figure.clear()
        if close_figure is not None:
            close_figure(figure)
