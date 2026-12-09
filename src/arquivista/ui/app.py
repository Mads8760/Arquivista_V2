"""CustomTkinter 6.0 desktop window for Agente Arquivista v2.0 (Humble View)."""

from __future__ import annotations

import queue
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from arquivista.paths import get_icon_path
from arquivista.pipeline import LibraryWorker, ProcessingResult, ProgressEvent
from arquivista.search import FilterCriteria
from arquivista.ui.charts import render_dashboard_charts
from arquivista.ui.lifecycle import (
    DebounceScheduler,
    default_cache_path,
    drain_worker_queue,
    shutdown_app_resources,
)
from arquivista.ui.presenter import ArticleDetail, LibraryPresenter, TABLE_COLUMN_LABELS
from arquivista.ui.theme import ARCHIE_THEME, load_mascote_image

_POLL_INTERVAL_MS = 80
_DEBOUNCE_MS = 250


class ArchivistWindow(ctk.CTk):
    """Main CustomTkinter application window delegating state/logic to LibraryPresenter."""

    def __init__(self) -> None:
        super().__init__()
        self._theme = ARCHIE_THEME
        self._presenter = LibraryPresenter()
        self._event_queue: queue.Queue = queue.Queue()
        self._worker: LibraryWorker | None = None
        self._poll_after_id: str | None = None
        self._filter_debouncer = DebounceScheduler(
            self.after,
            self.after_cancel,
            delay_ms=_DEBOUNCE_MS,
        )
        self._mascote_ctk_image: ctk.CTkImage | None = None

        self.title("Agente Arquivista v2.0")
        self.geometry("1280x860")
        self.minsize(1040, 720)
        self.configure(fg_color=self._theme.bg_app)
        if sys.platform == "win32":
            icon_path = get_icon_path()
            if icon_path.is_file():
                try:
                    self.iconbitmap(str(icon_path))
                except Exception:
                    pass
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Tk variables (filter entries omit textvariable so CustomTkinter 6.0 shows placeholders)
        self._folder_var = tk.StringVar(value="")
        self._status_var = tk.StringVar(value=self._presenter.status_message)
        self._force_reprocess_var = tk.BooleanVar(value=False)
        self._filter_error_var = tk.StringVar(value="")
        self._footer_count_var = tk.StringVar(value="0 artigos exibidos")

        self._configure_ttk_styles()
        self._build_layout()

        self._poll_after_id = self.after(_POLL_INTERVAL_MS, self._poll_queue)

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Archie.Treeview",
            background=self._theme.bg_surface,
            foreground=self._theme.text_primary,
            fieldbackground=self._theme.bg_surface,
            rowheight=28,
            font=("Georgia", 10),
        )
        style.map(
            "Archie.Treeview",
            background=[("selected", self._theme.accent)],
            foreground=[("selected", self._theme.text_on_dark)],
        )
        style.configure(
            "Archie.Treeview.Heading",
            background=self._theme.bg_subtle,
            foreground=self._theme.text_primary,
            font=("Georgia", 10, "bold"),
            padding=(8, 6),
            relief="flat",
        )
        style.map(
            "Archie.Treeview.Heading",
            background=[("active", self._theme.border)],
        )

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # 1. Header with Archie Mascot
        header = ctk.CTkFrame(self, fg_color=self._theme.bg_header, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        mascote_pil = load_mascote_image(size=(60, 60))
        if mascote_pil is not None:
            self._mascote_ctk_image = ctk.CTkImage(
                light_image=mascote_pil,
                dark_image=mascote_pil,
                size=(60, 60),
            )
            ctk.CTkLabel(header, text="", image=self._mascote_ctk_image).grid(
                row=0, column=0, rowspan=2, padx=(18, 12), pady=12
            )
        else:
            ctk.CTkLabel(
                header,
                text="Archie",
                font=ctk.CTkFont(family="Georgia", size=14, weight="bold"),
                text_color=self._theme.text_on_dark,
            ).grid(row=0, column=0, rowspan=2, padx=(18, 12), pady=12)

        ctk.CTkLabel(
            header,
            text="Agente Arquivista",
            font=ctk.CTkFont(family="Georgia", size=22, weight="bold"),
            text_color=self._theme.text_on_dark,
            anchor="w",
        ).grid(row=0, column=1, sticky="sw", pady=(12, 0))

        ctk.CTkLabel(
            header,
            text='Archie — "O conhecimento é a maior arma que temos"',
            font=ctk.CTkFont(family="Georgia", size=11, slant="italic"),
            text_color=self._theme.text_on_dark,
            anchor="w",
        ).grid(row=1, column=1, sticky="nw", pady=(0, 12))

        # 2. Library & Processing Controls
        controls = ctk.CTkFrame(
            self,
            fg_color=self._theme.bg_surface,
            border_color=self._theme.border,
            border_width=1,
            corner_radius=10,
        )
        controls.grid(row=1, column=0, sticky="ew", padx=14, pady=(12, 6))
        controls.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            controls,
            text="Pasta dos PDFs:",
            text_color=self._theme.text_primary,
            font=ctk.CTkFont(family="Georgia", size=12, weight="bold"),
        ).grid(row=0, column=0, padx=(12, 8), pady=(10, 6), sticky="w")

        ctk.CTkEntry(
            controls,
            textvariable=self._folder_var,
            state="readonly",
            fg_color=self._theme.bg_subtle,
            text_color=self._theme.text_primary,
            border_color=self._theme.border,
        ).grid(row=0, column=1, padx=4, pady=(10, 6), sticky="ew")

        ctk.CTkButton(
            controls,
            text="Procurar",
            width=110,
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
            text_color=self._theme.text_on_dark,
            command=self._on_select_folder,
        ).grid(row=0, column=2, padx=6, pady=(10, 6))

        self._btn_process = ctk.CTkButton(
            controls,
            text="Processar PDFs",
            width=140,
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
            text_color=self._theme.text_on_dark,
            command=self._on_start_processing,
        )
        self._btn_process.grid(row=0, column=3, padx=6, pady=(10, 6))

        self._btn_cancel = ctk.CTkButton(
            controls,
            text="Cancelar",
            width=100,
            fg_color=self._theme.danger,
            hover_color="#7A1F20",
            text_color=self._theme.text_on_dark,
            state="disabled",
            command=self._on_cancel_processing,
        )
        self._btn_cancel.grid(row=0, column=4, padx=(6, 12), pady=(10, 6))

        ctk.CTkCheckBox(
            controls,
            text="Reprocessar tudo (ignorar cache)",
            variable=self._force_reprocess_var,
            text_color=self._theme.text_primary,
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
        ).grid(row=1, column=0, columnspan=2, padx=12, pady=(2, 8), sticky="w")

        self._progress_bar = ctk.CTkProgressBar(
            controls,
            progress_color=self._theme.accent,
            fg_color=self._theme.bg_subtle,
        )
        self._progress_bar.set(0.0)
        self._progress_bar.grid(row=1, column=2, columnspan=3, padx=12, pady=(2, 8), sticky="ew")

        ctk.CTkLabel(
            controls,
            textvariable=self._status_var,
            text_color=self._theme.text_muted,
            anchor="w",
        ).grid(row=2, column=0, columnspan=5, padx=12, pady=(0, 8), sticky="ew")

        # 3. Real-time Filters Bar
        filters = ctk.CTkFrame(
            self,
            fg_color=self._theme.bg_surface,
            border_color=self._theme.border,
            border_width=1,
            corner_radius=10,
        )
        filters.grid(row=2, column=0, sticky="ew", padx=14, pady=6)
        for col in (1, 3, 5, 7):
            filters.grid_columnconfigure(col, weight=1)

        filter_specs = [
            ("Título:", "_entry_titulo", "Buscar título...", 0),
            ("Autor:", "_entry_autor", "Buscar autor...", 2),
            ("Ano:", "_entry_ano", "2024 ou 2020-2024", 4),
            ("Palavras-chave:", "_entry_kw", "Ex: educação, ia", 6),
        ]
        for label_text, attr_name, placeholder, col_idx in filter_specs:
            ctk.CTkLabel(
                filters,
                text=label_text,
                text_color=self._theme.text_primary,
                font=ctk.CTkFont(family="Georgia", size=11, weight="bold"),
            ).grid(row=0, column=col_idx, padx=(10, 4), pady=(8, 4), sticky="w")
            entry = ctk.CTkEntry(
                filters,
                placeholder_text=placeholder,
                fg_color=self._theme.bg_app,
                text_color=self._theme.text_primary,
                border_color=self._theme.border,
            )
            entry.grid(row=0, column=col_idx + 1, padx=(0, 8), pady=(8, 4), sticky="ew")
            entry.bind("<KeyRelease>", lambda _e: self._schedule_filter_update())
            entry.bind("<<Paste>>", lambda _e: self._schedule_filter_update())
            setattr(self, attr_name, entry)

        ctk.CTkButton(
            filters,
            text="Limpar",
            width=90,
            fg_color=self._theme.bg_subtle,
            hover_color=self._theme.border,
            text_color=self._theme.text_primary,
            command=self._on_clear_filters,
        ).grid(row=0, column=8, padx=(4, 10), pady=(8, 4))

        ctk.CTkLabel(
            filters,
            textvariable=self._filter_error_var,
            text_color=self._theme.danger,
            anchor="w",
        ).grid(row=1, column=0, columnspan=9, padx=12, pady=(0, 6), sticky="ew")

        # 4. Main Content Tabs (WCAG AA contrast >= 6.6:1 across all tab states)
        self._tabs = ctk.CTkTabview(
            self,
            anchor="nw",
            corner_radius=10,
            border_width=1,
            border_color=self._theme.border,
            fg_color=self._theme.bg_surface,
            segmented_button_fg_color=self._theme.bg_header,
            segmented_button_selected_color=self._theme.accent,
            segmented_button_selected_hover_color=self._theme.accent_hover,
            segmented_button_unselected_color=self._theme.bg_header,
            segmented_button_unselected_hover_color=self._theme.text_muted,
            text_color=self._theme.text_on_dark,
        )
        self._tabs.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 6))

        tab_table = self._tabs.add("Tabela e Detalhes")
        tab_charts = self._tabs.add("Visualização Gráfica")
        tab_insights = self._tabs.add("Insights do Archie")

        self._build_table_and_details_tab(tab_table)
        self._build_charts_tab(tab_charts)
        self._build_insights_tab(tab_insights)

        # 5. Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew", padx=14, pady=(4, 12))
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            footer,
            textvariable=self._footer_count_var,
            text_color=self._theme.text_muted,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            footer,
            text="Exportar CSV",
            width=140,
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
            text_color=self._theme.text_on_dark,
            command=self._on_export_csv,
        ).grid(row=0, column=1, sticky="e")

    def _build_table_and_details_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=3)
        parent.grid_columnconfigure(1, weight=2)

        # Table container
        table_frame = ctk.CTkFrame(parent, fg_color=self._theme.bg_surface)
        table_frame.grid(row=0, column=0, sticky="nsew", padx=(4, 8), pady=4)
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        cols = tuple(TABLE_COLUMN_LABELS.keys())
        self._tree = ttk.Treeview(
            table_frame,
            columns=cols,
            show="headings",
            style="Archie.Treeview",
        )
        for col in cols:
            self._tree.heading(
                col,
                text=self._presenter.column_heading_label(col),
                command=lambda c=col: self._on_sort_column(c),
            )
        self._tree.column("caminho_relativo", width=210, anchor="w")
        self._tree.column("titulo", width=280, anchor="w")
        self._tree.column("autor", width=180, anchor="w")
        self._tree.column("ano", width=70, anchor="center")

        self._tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self._tree.bind("<Double-1>", self._on_tree_double_click)
        self._tree.grid(row=0, column=0, sticky="nsew")

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self._tree.yview)
        v_scroll.grid(row=0, column=1, sticky="ns")
        self._tree.configure(yscrollcommand=v_scroll.set)

        # Details panel
        details = ctk.CTkFrame(
            parent,
            fg_color=self._theme.bg_app,
            border_color=self._theme.border,
            border_width=1,
            corner_radius=8,
        )
        details.grid(row=0, column=1, sticky="nsew", padx=(4, 4), pady=4)
        details.grid_columnconfigure(0, weight=1)
        details.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(
            details,
            text="Detalhes do Artigo",
            font=ctk.CTkFont(family="Georgia", size=14, weight="bold"),
            text_color=self._theme.text_primary,
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(10, 4), sticky="ew")

        self._detail_title = ctk.CTkLabel(
            details,
            text="Selecione um artigo na tabela.",
            font=ctk.CTkFont(family="Georgia", size=12, weight="bold"),
            text_color=self._theme.text_primary,
            wraplength=360,
            justify="left",
            anchor="w",
        )
        self._detail_title.grid(row=1, column=0, padx=12, pady=4, sticky="ew")

        self._detail_meta = ctk.CTkLabel(
            details,
            text="",
            text_color=self._theme.text_muted,
            wraplength=360,
            justify="left",
            anchor="w",
        )
        self._detail_meta.grid(row=2, column=0, padx=12, pady=2, sticky="ew")

        self._detail_keywords = ctk.CTkLabel(
            details,
            text="",
            text_color=self._theme.text_primary,
            wraplength=360,
            justify="left",
            anchor="w",
        )
        self._detail_keywords.grid(row=3, column=0, padx=12, pady=(2, 6), sticky="ew")

        ctk.CTkLabel(
            details,
            text="Resumo:",
            font=ctk.CTkFont(family="Georgia", size=11, weight="bold"),
            text_color=self._theme.text_primary,
            anchor="w",
        ).grid(row=4, column=0, padx=12, pady=(4, 2), sticky="w")

        self._detail_abstract = ctk.CTkTextbox(
            details,
            fg_color=self._theme.bg_surface,
            text_color=self._theme.text_primary,
            border_color=self._theme.border,
            border_width=1,
            wrap="word",
        )
        self._detail_abstract.configure(state="disabled")
        self._detail_abstract.grid(row=5, column=0, padx=12, pady=4, sticky="nsew")

        self._btn_open_pdf = ctk.CTkButton(
            details,
            text="Abrir PDF Original",
            fg_color=self._theme.accent,
            hover_color=self._theme.accent_hover,
            text_color=self._theme.text_on_dark,
            state="disabled",
            command=self._on_open_selected_pdf,
        )
        self._btn_open_pdf.grid(row=6, column=0, padx=12, pady=(6, 10), sticky="ew")

    def _build_charts_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        self._fig = Figure(figsize=(11, 4.5))
        self._canvas = FigureCanvasTkAgg(self._fig, master=parent)
        self._canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        render_dashboard_charts(self._fig, self._presenter.filtered_df, theme=self._theme)
        self._canvas.draw_idle()

    def _build_insights_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        self._insights_box = ctk.CTkTextbox(
            parent,
            fg_color=self._theme.bg_app,
            text_color=self._theme.text_primary,
            border_color=self._theme.border,
            border_width=1,
            font=ctk.CTkFont(family="Georgia", size=12),
            wrap="word",
        )
        self._insights_box.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self._render_insights()

    def _schedule_filter_update(self) -> None:
        self._filter_debouncer.trigger(self._apply_current_filters)

    def _reset_filter_inputs(self) -> None:
        self._filter_debouncer.cancel()
        for entry in (self._entry_titulo, self._entry_autor, self._entry_ano, self._entry_kw):
            entry.delete(0, tk.END)
        self._filter_error_var.set("")

    def _apply_current_filters(self) -> None:
        criteria = FilterCriteria(
            titulo=self._entry_titulo.get(),
            autor=self._entry_autor.get(),
            ano=self._entry_ano.get(),
            palavras_chave=self._entry_kw.get(),
        )
        ok, message = self._presenter.apply_filters(criteria)
        if not ok:
            self._filter_error_var.set(message)
            return
        self._filter_error_var.set("")
        self._status_var.set(self._presenter.status_message)
        self._refresh_views()

    def _on_clear_filters(self) -> None:
        self._reset_filter_inputs()
        self._presenter.clear_filters()
        self._status_var.set(self._presenter.status_message)
        self._refresh_views()

    def _on_select_folder(self) -> None:
        folder = filedialog.askdirectory(title="Selecione a pasta de artigos PDF")
        if not folder:
            return
        self._reset_filter_inputs()
        self._folder_var.set(folder)
        status = self._presenter.select_folder(folder)
        self._status_var.set(status)
        self._progress_bar.set(0.0)
        self._refresh_views()

    def _on_start_processing(self) -> None:
        if self._presenter.selected_folder is None:
            messagebox.showwarning("Aviso", "Por favor, selecione uma pasta válida primeiro.")
            return
        if self._worker is not None and self._worker.is_running:
            return

        self._btn_process.configure(state="disabled")
        self._btn_cancel.configure(state="normal")
        self._progress_bar.set(0.0)
        self._status_var.set("Descobrindo PDFs na pasta e subpastas...")

        # Fresh one-shot LibraryWorker instance per execution
        self._worker = LibraryWorker(
            self._presenter.selected_folder,
            self._event_queue,
            cache_path=default_cache_path(),
            force_reprocess=self._force_reprocess_var.get(),
        )
        self._worker.start()

    def _on_cancel_processing(self) -> None:
        if self._worker is not None and self._worker.is_running:
            self._worker.cancel()
            self._btn_cancel.configure(state="disabled")
            self._status_var.set("Cancelando processamento...")

    def _poll_queue(self) -> None:
        finished = drain_worker_queue(
            self._event_queue,
            on_progress=self._handle_progress,
            on_done=self._handle_done,
            on_cancelled=self._handle_done,
            on_error=self._handle_error,
        )
        if finished:
            self._btn_process.configure(state="normal")
            self._btn_cancel.configure(state="disabled")
        self._poll_after_id = self.after(_POLL_INTERVAL_MS, self._poll_queue)

    def _handle_progress(self, event: ProgressEvent) -> None:
        ratio = event.current / event.total if event.total else 0.0
        self._progress_bar.set(ratio)
        origin = {"cache": "cache", "disk": "disco", "error": "erro"}[event.source]
        self._status_var.set(
            f"Processando [{event.current}/{event.total}] ({origin}): {event.caminho_relativo}"
        )

    def _handle_done(self, result: ProcessingResult) -> None:
        self._reset_filter_inputs()
        self._progress_bar.set(1.0 if not result.cancelled else self._progress_bar.get())
        self._presenter.load_records(result.records, summary=result)
        self._status_var.set(self._presenter.status_message)
        self._refresh_views()

    def _handle_error(self, message: str) -> None:
        self._status_var.set("Erro ao processar a pasta selecionada.")
        messagebox.showerror("Erro de Processamento", message)

    def _refresh_views(self) -> None:
        self._refresh_table()
        self._render_detail_panel(self._presenter.selected_article)
        render_dashboard_charts(self._fig, self._presenter.filtered_df, theme=self._theme)
        self._canvas.draw_idle()
        self._render_insights()
        total = len(self._presenter.full_df)
        shown = len(self._presenter.filtered_df)
        self._footer_count_var.set(f"Exibindo {shown} de {total} artigos")

    def _refresh_table(self) -> None:
        for item_id in self._tree.get_children():
            self._tree.delete(item_id)
        for col in TABLE_COLUMN_LABELS:
            self._tree.heading(col, text=self._presenter.column_heading_label(col))
        for idx, values in enumerate(self._presenter.get_table_rows()):
            self._tree.insert("", tk.END, iid=str(idx), values=values)

    def _on_sort_column(self, column: str) -> None:
        if self._presenter.filtered_df.empty:
            return
        self._presenter.toggle_sort(column)
        self._refresh_table()
        self._render_detail_panel(None)

    def _on_tree_select(self, _event=None) -> None:
        selection = self._tree.selection()
        if not selection:
            self._render_detail_panel(None)
            return
        detail = self._presenter.select_row(int(selection[0]))
        self._render_detail_panel(detail)

    def _on_tree_double_click(self, event=None) -> None:
        if event is not None:
            if self._tree.identify_region(event.x, event.y) not in ("cell", "tree"):
                return
            row_id = self._tree.identify_row(event.y)
            if not row_id:
                return
            self._tree.selection_set(row_id)
        self._on_tree_select()
        if self._presenter.selected_article is not None:
            self._on_open_selected_pdf()

    def _render_detail_panel(self, detail: ArticleDetail | None) -> None:
        if detail is None:
            self._detail_title.configure(text="Selecione um artigo na tabela.")
            self._detail_meta.configure(text="")
            self._detail_keywords.configure(text="")
            self._set_textbox_content(self._detail_abstract, "")
            self._btn_open_pdf.configure(state="disabled")
            return

        self._detail_title.configure(text=detail.titulo)
        self._detail_meta.configure(
            text=f"Autor(es): {detail.autor}\nAno: {detail.ano_display}  |  Arquivo: {detail.caminho_relativo}"
        )
        self._detail_keywords.configure(text=f"Palavras-chave: {detail.palavras_chave_display}")
        abstract_text = (
            f"[Erro na leitura: {detail.erro}]\n\n{detail.resumo_display}"
            if detail.erro
            else detail.resumo_display
        )
        self._set_textbox_content(self._detail_abstract, abstract_text)
        self._btn_open_pdf.configure(state="normal")

    def _render_insights(self) -> None:
        insights = self._presenter.get_insights()
        self._set_textbox_content(self._insights_box, insights.summary_text)

    @staticmethod
    def _set_textbox_content(box: ctk.CTkTextbox, text: str) -> None:
        box.configure(state="normal")
        box.delete("1.0", tk.END)
        box.insert("1.0", text)
        box.configure(state="disabled")

    def _on_open_selected_pdf(self) -> None:
        try:
            self._presenter.open_selected_pdf()
        except Exception as exc:
            messagebox.showerror("Erro ao Abrir PDF", str(exc))

    def _on_export_csv(self) -> None:
        if self._presenter.filtered_df.empty:
            messagebox.showwarning("Aviso", "Não há resultados para exportar.")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Arquivos CSV", "*.csv")],
            title="Exportar Resultados para CSV",
        )
        if not file_path:
            return
        try:
            saved = self._presenter.export_csv(file_path)
            messagebox.showinfo("Exportação Concluída", f"Resultados salvos em:\n{saved}")
        except Exception as exc:
            messagebox.showerror("Erro ao Exportar", str(exc))

    def on_closing(self) -> None:
        """Cleanly cancel timers/debouncers, stop active worker, release figure, and destroy."""
        shutdown_app_resources(
            cancel_timer=self.after_cancel,
            timer_ids=(self._poll_after_id,),
            debouncers=(self._filter_debouncer,),
            worker=self._worker,
            figure=getattr(self, "_fig", None),
        )
        self._poll_after_id = None
        self.destroy()


def main() -> None:
    """Launch the Agente Arquivista v2.0 desktop application."""
    ctk.set_appearance_mode("light")
    window = ArchivistWindow()
    window.mainloop()
