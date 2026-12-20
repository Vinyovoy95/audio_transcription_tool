"""Shared look and small widgets for the CustomTkinter window."""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk
from typing import Callable

import customtkinter as ctk

ACCENT = "#2563eb"
ACCENT_HOVER = "#1d4ed8"
OK = "#16a34a"
WARN = "#d97706"
BAD = "#dc2626"
MUTED = ("#6b7280", "#9ca3af")
CARD = ("#ffffff", "#1f2937")
BG = ("#f3f4f6", "#111827")


def setup() -> None:
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family="Segoe UI", size=size, weight=weight)


def header(parent, title: str, subtitle: str) -> ctk.CTkFrame:
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(frame, text=title, font=font(22, "bold"), anchor="w").pack(fill="x")
    ctk.CTkLabel(frame, text=subtitle, font=font(13), text_color=MUTED,
                 anchor="w", justify="left", wraplength=760).pack(fill="x", pady=(2, 0))
    return frame


def card(parent) -> ctk.CTkFrame:
    return ctk.CTkFrame(parent, fg_color=CARD, corner_radius=12)


class FolderPicker(ctk.CTkFrame):
    """Label + text box + "Browse..." button for choosing a folder."""

    def __init__(self, parent, label: str, dialog_title: str | None = None):
        super().__init__(parent, fg_color="transparent")
        self.dialog_title = dialog_title or label
        self.var = tk.StringVar()
        ctk.CTkLabel(self, text=label, font=font(13, "bold"), anchor="w").pack(fill="x")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=(4, 0))
        self.entry = ctk.CTkEntry(row, textvariable=self.var, height=36,
                                  placeholder_text="Choose a folder...")
        self.entry.pack(side="left", fill="x", expand=True)
        self.button = ctk.CTkButton(row, text="Browse...", width=110, height=36,
                                    command=self.browse)
        self.button.pack(side="left", padx=(8, 0))

    def browse(self) -> None:
        chosen = filedialog.askdirectory(title=self.dialog_title,
                                         initialdir=self.get() or None)
        if chosen:
            self.var.set(os.path.normpath(chosen))

    def get(self) -> str:
        return self.var.get().strip()

    def set_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self.entry.configure(state=state)
        self.button.configure(state=state)


def results_table(parent, columns: list[tuple[str, str, int]]) -> ttk.Treeview:
    """A themed table. ``columns`` is a list of (id, heading, width)."""
    dark = ctk.get_appearance_mode() == "Dark"
    style = ttk.Style(parent)
    style.theme_use("clam")
    bg, fg, head = ("#1f2937", "#e5e7eb", "#374151") if dark else ("#ffffff", "#111827", "#e5e7eb")
    style.configure("Results.Treeview", background=bg, fieldbackground=bg, foreground=fg,
                    rowheight=28, borderwidth=0, font=("Segoe UI", 10))
    style.configure("Results.Treeview.Heading", background=head, foreground=fg,
                    relief="flat", font=("Segoe UI", 10, "bold"))
    style.map("Results.Treeview", background=[("selected", ACCENT)],
              foreground=[("selected", "#ffffff")])
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                        style="Results.Treeview")
    for cid, heading, width in columns:
        tree.heading(cid, text=heading, anchor="w")
        tree.column(cid, width=width, anchor="w", stretch=True)
    bar = ctk.CTkScrollbar(frame, command=tree.yview)
    tree.configure(yscrollcommand=bar.set)
    tree.pack(side="left", fill="both", expand=True)
    bar.pack(side="right", fill="y")
    tree.tag_configure("ok", foreground=OK)
    tree.tag_configure("warn", foreground=WARN)
    tree.tag_configure("bad", foreground=BAD)
    tree.frame = frame  # type: ignore[attr-defined]
    return tree


def open_path(path: str) -> None:
    if path and os.path.exists(path):
        os.startfile(path)  # type: ignore[attr-defined]  (Windows only)


class BackgroundTask:
    """Runs ``work`` in a thread; messages are delivered on the Tk thread.

    ``work(post)`` may call ``post(kind, payload)`` any number of times.
    ``on_message(kind, payload)`` receives them, then ``("done", result)``
    or ``("error", exception)`` at the end.
    """

    def __init__(self, widget, work: Callable, on_message: Callable[[str, object], None]):
        self.widget, self.work, self.on_message = widget, work, on_message
        self.queue: queue.Queue = queue.Queue()

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()
        self._poll()

    def _run(self) -> None:
        try:
            result = self.work(lambda kind, payload=None: self.queue.put((kind, payload)))
            self.queue.put(("done", result))
        except Exception as e:  # shown to the user in the window
            self.queue.put(("error", e))

    def _poll(self) -> None:
        finished = False
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            self.on_message(kind, payload)
            finished = finished or kind in ("done", "error")
        if not finished:
            self.widget.after(100, self._poll)
