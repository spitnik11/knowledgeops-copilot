"""Tkinter GUI for KnowledgeOps Copilot.

The GUI intentionally uses only Python's built-in Tkinter/ttk widgets so the
project stays easy to run, package, and maintain.  Dark mode is implemented with
standard ttk styles plus direct styling for tk.Text widgets, which do not fully
inherit ttk themes.
"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Iterable

from .config import DEFAULT_MIN_CONFIDENCE, runtime_root
from .document_loader import LoadedDocument, load_documents
from .freshness import find_exact_duplicates
from .logging_utils import log_query
from .search_engine import SearchEngine


# Centralized color palettes make future theme changes easy.
THEMES = {
    "dark": {
        "window_bg": "#111827",
        "panel_bg": "#1f2937",
        "text_bg": "#0f172a",
        "text_fg": "#e5e7eb",
        "muted_fg": "#9ca3af",
        "accent": "#38bdf8",
        "button_bg": "#374151",
        "button_active": "#4b5563",
        "entry_bg": "#111827",
        "entry_fg": "#f9fafb",
        "border": "#334155",
        "select_bg": "#2563eb",
    },
    "light": {
        "window_bg": "#f3f4f6",
        "panel_bg": "#ffffff",
        "text_bg": "#ffffff",
        "text_fg": "#111827",
        "muted_fg": "#4b5563",
        "accent": "#0369a1",
        "button_bg": "#e5e7eb",
        "button_active": "#d1d5db",
        "entry_bg": "#ffffff",
        "entry_fg": "#111827",
        "border": "#d1d5db",
        "select_bg": "#bfdbfe",
    },
}


class KnowledgeOpsApp(tk.Tk):
    """Main desktop GUI window."""

    def __init__(self) -> None:
        super().__init__()

        self.title("KnowledgeOps Copilot")
        self.geometry("1050x740")
        self.minsize(900, 620)

        self.documents: list[LoadedDocument] = []
        self.search_engine: SearchEngine | None = None
        self.selected_folder = tk.StringVar(value=str(runtime_root() / "sample_docs"))
        self.status_text = tk.StringVar(value="Select a folder and build the index.")
        self.confidence_threshold = tk.DoubleVar(value=DEFAULT_MIN_CONFIDENCE)
        self.dark_mode_enabled = tk.BooleanVar(value=True)

        self.style = ttk.Style(self)
        self.text_widgets: list[tk.Text] = []

        self._build_layout()
        self._apply_theme()

    def _build_layout(self) -> None:
        """Create all GUI widgets."""

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        header = ttk.Frame(self, padding=(14, 12), style="App.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(1, weight=1)

        title = ttk.Label(header, text="KnowledgeOps Copilot", font=("Segoe UI", 18, "bold"), style="Title.TLabel")
        title.grid(row=0, column=0, columnspan=3, sticky="w")

        theme_toggle = ttk.Checkbutton(
            header,
            text="Dark mode",
            variable=self.dark_mode_enabled,
            command=self._apply_theme,
            style="App.TCheckbutton",
        )
        theme_toggle.grid(row=0, column=3, sticky="e")

        subtitle = ttk.Label(
            header,
            text="Local document search with source-backed answers, freshness checks, and low-confidence refusal.",
            style="Muted.TLabel",
        )
        subtitle.grid(row=1, column=0, columnspan=4, sticky="w", pady=(2, 10))

        ttk.Label(header, text="Document folder:", style="App.TLabel").grid(row=2, column=0, sticky="w")
        folder_entry = ttk.Entry(header, textvariable=self.selected_folder, style="App.TEntry")
        folder_entry.grid(row=2, column=1, sticky="ew", padx=8)

        browse_button = ttk.Button(header, text="Browse", command=self._browse_folder, style="App.TButton")
        browse_button.grid(row=2, column=2, padx=(0, 8))

        index_button = ttk.Button(header, text="Build / Refresh Index", command=self._build_index, style="Accent.TButton")
        index_button.grid(row=2, column=3)

        controls = ttk.Frame(self, padding=(14, 0, 14, 8), style="App.TFrame")
        controls.grid(row=1, column=0, sticky="ew")
        controls.columnconfigure(1, weight=1)

        ttk.Label(controls, text="Confidence threshold:", style="App.TLabel").grid(row=0, column=0, sticky="w")
        threshold = ttk.Scale(
            controls,
            from_=0.01,
            to=0.6,
            variable=self.confidence_threshold,
            orient="horizontal",
            style="App.Horizontal.TScale",
        )
        threshold.grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Label(controls, textvariable=self.status_text, style="Muted.TLabel").grid(row=0, column=2, sticky="e")

        question_frame = ttk.Frame(self, padding=(14, 0, 14, 8), style="App.TFrame")
        question_frame.grid(row=2, column=0, sticky="ew")
        question_frame.columnconfigure(0, weight=1)

        self.question_entry = ttk.Entry(question_frame, font=("Segoe UI", 11), style="App.TEntry")
        self.question_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.question_entry.insert(0, "What is the password reset process?")
        self.question_entry.bind("<Return>", lambda _event: self._ask_question())

        ask_button = ttk.Button(question_frame, text="Ask", command=self._ask_question, style="Accent.TButton")
        ask_button.grid(row=0, column=1)

        main_area = ttk.PanedWindow(self, orient="horizontal", style="App.TPanedwindow")
        main_area.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 14))

        answer_frame = ttk.Frame(main_area, style="Card.TFrame")
        answer_frame.columnconfigure(0, weight=1)
        answer_frame.rowconfigure(1, weight=1)
        main_area.add(answer_frame, weight=3)

        ttk.Label(answer_frame, text="Answer", font=("Segoe UI", 12, "bold"), style="Section.TLabel").grid(
            row=0, column=0, sticky="w", padx=8, pady=(8, 0)
        )
        self.answer_text = tk.Text(answer_frame, wrap="word", height=12, relief="flat", borderwidth=0, padx=10, pady=10)
        self.answer_text.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.answer_text.insert("1.0", "Build the index, then ask a question.")
        self.text_widgets.append(self.answer_text)

        sources_frame = ttk.Frame(main_area, style="Card.TFrame")
        sources_frame.columnconfigure(0, weight=1)
        sources_frame.rowconfigure(1, weight=1)
        main_area.add(sources_frame, weight=2)

        ttk.Label(sources_frame, text="Sources", font=("Segoe UI", 12, "bold"), style="Section.TLabel").grid(
            row=0, column=0, sticky="w", padx=8, pady=(8, 0)
        )
        self.sources_text = tk.Text(sources_frame, wrap="word", height=12, relief="flat", borderwidth=0, padx=10, pady=10)
        self.sources_text.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.sources_text.insert("1.0", "Sources will appear here.")
        self.text_widgets.append(self.sources_text)

        footer = ttk.Label(
            self,
            text="Tip: Start with sample_docs, then test your own SOPs, notes, PDFs, Word files, and CSVs.",
            padding=(14, 0, 14, 12),
            style="Muted.TLabel",
        )
        footer.grid(row=4, column=0, sticky="ew")

    def _apply_theme(self) -> None:
        """Apply either the dark or light theme to ttk and tk widgets."""

        theme_name = "dark" if self.dark_mode_enabled.get() else "light"
        colors = THEMES[theme_name]

        # The clam theme is the most consistent built-in ttk theme for custom colors.
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.configure(bg=colors["window_bg"])

        self.style.configure("App.TFrame", background=colors["window_bg"])
        self.style.configure("Card.TFrame", background=colors["panel_bg"], relief="flat")
        self.style.configure("App.TLabel", background=colors["window_bg"], foreground=colors["text_fg"])
        self.style.configure("Title.TLabel", background=colors["window_bg"], foreground=colors["text_fg"])
        self.style.configure("Muted.TLabel", background=colors["window_bg"], foreground=colors["muted_fg"])
        self.style.configure("Section.TLabel", background=colors["panel_bg"], foreground=colors["text_fg"])
        self.style.configure("App.TCheckbutton", background=colors["window_bg"], foreground=colors["text_fg"])
        self.style.configure("App.TPanedwindow", background=colors["window_bg"])
        self.style.configure("App.Horizontal.TScale", background=colors["window_bg"], troughcolor=colors["border"])

        self.style.configure(
            "App.TButton",
            background=colors["button_bg"],
            foreground=colors["text_fg"],
            bordercolor=colors["border"],
            focusthickness=1,
            focuscolor=colors["accent"],
            padding=(10, 5),
        )
        self.style.map(
            "App.TButton",
            background=[("active", colors["button_active"]), ("pressed", colors["button_active"])],
            foreground=[("disabled", colors["muted_fg"])],
        )

        self.style.configure(
            "Accent.TButton",
            background=colors["accent"],
            foreground="#0f172a" if theme_name == "dark" else "#ffffff",
            bordercolor=colors["accent"],
            focusthickness=1,
            focuscolor=colors["accent"],
            padding=(10, 5),
        )
        self.style.map(
            "Accent.TButton",
            background=[("active", colors["accent"]), ("pressed", colors["accent"])],
        )

        self.style.configure(
            "App.TEntry",
            fieldbackground=colors["entry_bg"],
            foreground=colors["entry_fg"],
            bordercolor=colors["border"],
            insertcolor=colors["entry_fg"],
            padding=4,
        )

        self._style_text_widgets(self.text_widgets, colors)

    @staticmethod
    def _style_text_widgets(widgets: Iterable[tk.Text], colors: dict[str, str]) -> None:
        """Style tk.Text widgets, which are not fully controlled by ttk themes."""

        for widget in widgets:
            widget.configure(
                bg=colors["text_bg"],
                fg=colors["text_fg"],
                insertbackground=colors["text_fg"],
                selectbackground=colors["select_bg"],
                selectforeground=colors["text_fg"],
                highlightthickness=1,
                highlightbackground=colors["border"],
                highlightcolor=colors["accent"],
            )

    def _browse_folder(self) -> None:
        """Open a folder picker and store the selected path."""

        folder = filedialog.askdirectory(initialdir=str(Path.home() / "Desktop"))
        if folder:
            self.selected_folder.set(folder)

    def _build_index(self) -> None:
        """Load documents and build the search index."""

        folder = Path(self.selected_folder.get()).expanduser()
        if not folder.exists() or not folder.is_dir():
            messagebox.showerror("Folder not found", f"This folder does not exist:\n{folder}")
            return

        self.status_text.set("Indexing documents...")
        self.update_idletasks()

        documents, warnings = load_documents(folder)
        self.documents = documents
        self.search_engine = SearchEngine(documents)

        duplicate_groups = find_exact_duplicates(documents)
        status = f"Indexed {len(documents)} document(s)."
        if warnings:
            status += f" {len(warnings)} warning(s)."
        if duplicate_groups:
            status += f" {len(duplicate_groups)} duplicate group(s)."

        self.status_text.set(status)

        source_summary = [status, ""]
        if warnings:
            source_summary.append("Warnings:")
            source_summary.extend(f"- {warning}" for warning in warnings)
            source_summary.append("")

        if duplicate_groups:
            source_summary.append("Exact duplicate groups:")
            for names in duplicate_groups.values():
                source_summary.append("- " + ", ".join(names))
            source_summary.append("")

        source_summary.append("Indexed files:")
        source_summary.extend(f"- {document.name}" for document in documents)
        self._set_text(self.sources_text, "\n".join(source_summary))
        self._set_text(self.answer_text, "Index built. Ask a question to search these documents.")

    def _ask_question(self) -> None:
        """Search the index and display the answer/source bundle."""

        query = self.question_entry.get().strip()
        if not query:
            messagebox.showinfo("Question needed", "Type a question first.")
            return

        if not self.search_engine:
            self._build_index()
            if not self.search_engine:
                return

        bundle = self.search_engine.answer(query, min_confidence=self.confidence_threshold.get())
        log_path = log_query(query, bundle)

        self._set_text(self.answer_text, bundle.answer + f"\n\nQuery logged to:\n{log_path}")
        self._set_text(self.sources_text, self._format_sources(bundle.results))

    def _format_sources(self, results) -> str:
        """Format search results for the source panel."""

        if not results:
            return "No matching sources found."

        lines: list[str] = []
        for index, result in enumerate(results, start=1):
            stale_flag = "STALE" if result.freshness.is_stale else "fresh"
            lines.extend(
                [
                    f"[{index}] {result.file_name}",
                    f"Path: {result.file_path}",
                    f"Score: {result.score} | Confidence: {result.confidence}",
                    f"Modified: {result.freshness.modified_date} | Age: {result.freshness.age_days} days | {stale_flag}",
                    "Snippet:",
                    result.snippet,
                    "",
                ]
            )
        return "\n".join(lines)

    @staticmethod
    def _set_text(widget: tk.Text, text: str) -> None:
        """Replace the text inside a Text widget."""

        widget.delete("1.0", "end")
        widget.insert("1.0", text)
