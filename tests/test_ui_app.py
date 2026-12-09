"""TDD suite for GUI lifecycle helpers, CustomTkinter app integrity, and conditional smoke test."""

from __future__ import annotations

import ast
import importlib.util
import os
from pathlib import Path
import queue
import sys

from matplotlib.figure import Figure
import pytest

from arquivista.paths import get_base_dir
from arquivista.pipeline import ProcessingResult, ProgressEvent

HAS_TK = importlib.util.find_spec("tkinter") is not None


def test_debounce_scheduler_cancels_previous_timer_and_runs_latest_callback() -> None:
    from arquivista.ui.lifecycle import DebounceScheduler

    scheduled: dict[int, tuple[int, object]] = {}
    cancelled: list[int] = []
    next_id = 0

    def fake_schedule(delay_ms: int, callback):
        nonlocal next_id
        next_id += 1
        scheduled[next_id] = (delay_ms, callback)
        return next_id

    def fake_cancel(handle: int) -> None:
        cancelled.append(handle)
        scheduled.pop(handle, None)

    executed: list[str] = []
    debouncer = DebounceScheduler(fake_schedule, fake_cancel, delay_ms=250)

    # Calling cancel() before any trigger is a safe no-op
    debouncer.cancel()
    assert cancelled == []

    debouncer.trigger(lambda: executed.append("first"))
    debouncer.trigger(lambda: executed.append("second"))
    debouncer.trigger(lambda: executed.append("third"))

    assert cancelled == [1, 2]
    assert list(scheduled.keys()) == [3]
    delay, cb = scheduled.pop(3)
    assert delay == 250
    cb()
    assert executed == ["third"]

    # Triggering and cancelling before fire prevents callback execution (timer 3 already fired)
    debouncer.trigger(lambda: executed.append("never"))
    debouncer.cancel()
    assert cancelled == [1, 2, 4]
    assert scheduled == {}


def test_drain_worker_queue_dispatches_progress_done_cancelled_and_error() -> None:
    from arquivista.ui.lifecycle import drain_worker_queue

    progress_ev = ProgressEvent(
        current=1,
        total=2,
        arquivo="a.pdf",
        caminho_relativo="a.pdf",
        source="disk",
        from_cache=0,
        from_disk=1,
        errors=0,
    )
    done_res = ProcessingResult(records=[], total=2, from_cache=0, from_disk=2, errors=0, cancelled=False)
    cancel_res = ProcessingResult(records=[], total=2, from_cache=0, from_disk=1, errors=0, cancelled=True)

    # Progress-only batch returns False (worker still active)
    q_prog: queue.Queue = queue.Queue()
    q_prog.put(("progress", progress_ev))
    seen: list[tuple[str, object]] = []
    finished = drain_worker_queue(
        q_prog,
        on_progress=lambda ev: seen.append(("progress", ev)),
        on_done=lambda res: seen.append(("done", res)),
        on_cancelled=lambda res: seen.append(("cancelled", res)),
        on_error=lambda msg: seen.append(("error", msg)),
    )
    assert finished is False
    assert seen == [("progress", progress_ev)]

    # Terminal events return True and preserve order
    for kind, payload in (("done", done_res), ("cancelled", cancel_res), ("error", "falha crítica")):
        q_term: queue.Queue = queue.Queue()
        q_term.put(("progress", progress_ev))
        q_term.put((kind, payload))
        seen.clear()
        finished = drain_worker_queue(
            q_term,
            on_progress=lambda ev: seen.append(("progress", ev)),
            on_done=lambda res: seen.append(("done", res)),
            on_cancelled=lambda res: seen.append(("cancelled", res)),
            on_error=lambda msg: seen.append(("error", msg)),
        )
        assert finished is True
        assert seen == [("progress", progress_ev), (kind, payload)]


def test_shutdown_app_resources_cancels_timers_stops_worker_and_closes_figure() -> None:
    from arquivista.ui.lifecycle import DebounceScheduler, shutdown_app_resources

    events: list[str] = []

    def fake_schedule(delay_ms: int, cb):
        return "deb_timer_1"

    def fake_cancel(handle: str) -> None:
        if handle == "already_fired":
            raise RuntimeError("timer expired")
        events.append(f"cancel:{handle}")

    debouncer = DebounceScheduler(fake_schedule, fake_cancel, delay_ms=250)
    debouncer.trigger(lambda: None)

    class _FakeWorker:
        def __init__(self) -> None:
            self.is_running = True

        def cancel(self) -> None:
            events.append("worker:cancel")

        def join(self, timeout: float | None = None) -> None:
            events.append(f"worker:join:{timeout}")
            self.is_running = False

    fig = Figure(figsize=(6, 3))
    fig.add_subplot(1, 1, 1)
    assert len(fig.axes) == 1

    worker = _FakeWorker()
    shutdown_app_resources(
        cancel_timer=fake_cancel,
        timer_ids=[None, "poll_timer", "already_fired"],
        debouncers=(debouncer,),
        worker=worker,
        figure=fig,
        close_figure=lambda f: events.append(f"close_fig:{len(f.axes)}"),
        join_timeout=1.5,
    )

    assert len(fig.axes) == 0
    assert events == [
        "cancel:deb_timer_1",
        "cancel:poll_timer",
        "worker:cancel",
        "worker:join:1.5",
        "close_fig:0",
    ]


def test_default_cache_path_uses_user_home_directory(tmp_path: Path) -> None:
    from arquivista.ui.lifecycle import default_cache_path

    custom = default_cache_path(home=tmp_path)
    assert custom == tmp_path / ".agente_arquivista" / "cache.sqlite3"
    assert default_cache_path().parent == Path.home() / ".agente_arquivista"


def test_app_and_main_modules_have_valid_ast_and_expected_entrypoint_structure() -> None:
    base = get_base_dir()
    app_path = base / "src" / "arquivista" / "ui" / "app.py"
    main_path = base / "src" / "arquivista" / "__main__.py"

    assert app_path.is_file()
    assert main_path.is_file()

    app_tree = ast.parse(app_path.read_text(encoding="utf-8"), filename=str(app_path))
    main_tree = ast.parse(main_path.read_text(encoding="utf-8"), filename=str(main_path))

    classes = {node.name: node for node in app_tree.body if isinstance(node, ast.ClassDef)}
    funcs = {node.name for node in app_tree.body if isinstance(node, ast.FunctionDef)}
    assert "ArchivistWindow" in classes
    assert "main" in funcs

    methods = {
        node.name: node for node in classes["ArchivistWindow"].body if isinstance(node, ast.FunctionDef)
    }
    expected_methods = {
        "on_closing",
        "_poll_queue",
        "_schedule_filter_update",
        "_reset_filter_inputs",
        "_on_tree_select",
        "_on_tree_double_click",
        "_render_insights",
    }
    assert expected_methods.issubset(methods.keys())

    # Regression Gap 1 (UI-01): CTkTabview must use light text_on_dark on dark tab buttons
    tabview_calls = [
        node
        for node in ast.walk(app_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "CTkTabview"
    ]
    assert len(tabview_calls) == 1
    tabview_kw = {kw.arg: ast.unparse(kw.value) for kw in tabview_calls[0].keywords if kw.arg}
    assert "text_on_dark" in tabview_kw.get("text_color", "")
    assert "bg_header" in tabview_kw.get("segmented_button_unselected_color", "")
    # Tabs must be left-aligned ("nw") and match the bordered card styling of controls/filters
    assert tabview_kw.get("anchor") == "'nw'"
    assert tabview_kw.get("corner_radius") == "10"
    assert tabview_kw.get("border_width") == "1"
    assert "border" in tabview_kw.get("border_color", "")

    # Regression Gap 2 (UI-03): _on_select_folder and _handle_done must reset filter inputs/debouncer
    for method_name in ("_on_select_folder", "_handle_done", "_on_clear_filters"):
        called_attrs = {
            node.func.attr
            for node in ast.walk(methods[method_name])
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        }
        assert "_reset_filter_inputs" in called_attrs, f"{method_name} must call _reset_filter_inputs"

    # Regression Gap 3 (UI-04): _on_tree_double_click must guard header/empty clicks via identify_region
    dbl_attrs = {
        node.func.attr
        for node in ast.walk(methods["_on_tree_double_click"])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    }
    assert "identify_region" in dbl_attrs
    assert "identify_row" in dbl_attrs

    # Regression Gap 4 (UI-03 / CustomTkinter 6.0): CTkEntry with placeholder_text must not set textvariable
    for node in ast.walk(app_tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "CTkEntry"
        ):
            kw_names = {kw.arg for kw in node.keywords if kw.arg}
            if "placeholder_text" in kw_names:
                assert "textvariable" not in kw_names

    # Ensure no deprecated fitz, blocking subprocess.run, or artificial time.sleep
    for tree in (app_tree, main_tree):
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(alias.name != "fitz" for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert node.module != "fitz"
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                assert node.func.attr not in {"sleep", "run"}


@pytest.mark.skipif(
    not HAS_TK or (sys.platform not in ("win32", "darwin") and not os.environ.get("DISPLAY")),
    reason="Requer tkinter (python3-tk) e ambiente gráfico ativo para smoke test da janela",
)
def test_archivist_window_smoke_when_tkinter_and_display_available() -> None:
    from arquivista.ui.app import ArchivistWindow

    win = ArchivistWindow()
    win.update_idletasks()
    assert win._tabs.cget("anchor") == "nw"
    assert win._tabs.cget("corner_radius") == 10
    assert win._tabs.cget("border_width") == 1
    win.on_closing()
