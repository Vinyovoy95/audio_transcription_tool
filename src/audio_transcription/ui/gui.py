"""Graphical window (CustomTkinter) for the Audio Transcription Tool."""

from __future__ import annotations

import os
import sys
import threading
from tkinter import messagebox

import customtkinter as ctk

from .. import __version__, services
from ..adapters import archives
from ..core.rules import DEFAULT_MODEL, LANGUAGES, MODELS, format_duration, is_error
from . import theme

MODEL_HINTS = {
    "tiny": "fastest, lowest quality",
    "base": "fast, good quality (default)",
    "small": "slower, better quality",
    "medium": "slow, high quality",
    "large": "very slow, best quality",
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        theme.setup()
        self.title(f"Audio Transcription Tool {__version__}")
        self.geometry("960x780")
        self.minsize(820, 660)
        self.configure(fg_color=theme.BG)
        self.result: services.TranscriptionResult | None = None
        self.quiet = False   # True during the automatic build check (no pop-ups)
        self.entries: dict[str, dict] = {}
        self.stop_event = threading.Event()
        self._build()

    def _build(self) -> None:
        pad = {"padx": 24}
        theme.header(self, "Audio Transcription Tool",
                     "Transcribes every audio file in a folder (and inside .zip/.rar archives) "
                     "with OpenAI Whisper, running on this computer. The result is a JSON report "
                     "with file details and the transcribed text."
                     ).pack(fill="x", pady=(20, 12), **pad)

        box = theme.card(self)
        box.pack(fill="x", **pad)
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=16)
        self.source = theme.FolderPicker(inner, "Folder with the audio files", "Directory for analysis")
        self.source.pack(fill="x")
        self.output = theme.FolderPicker(inner, "Where to save the report",
                                         "Where to save the transcription reports?")
        self.output.pack(fill="x", pady=(10, 0))
        self.source.var.trace_add("write", self._default_output)

        opts = ctk.CTkFrame(inner, fg_color="transparent")
        opts.pack(fill="x", pady=(12, 0))
        ctk.CTkLabel(opts, text="Model", font=theme.font(13, "bold")).pack(side="left")
        self.model_var = ctk.StringVar(value=DEFAULT_MODEL)
        self.model_menu = ctk.CTkOptionMenu(opts, values=MODELS, variable=self.model_var, width=110,
                                            command=lambda _: self._model_hint())
        self.model_menu.pack(side="left", padx=(8, 4))
        self.hint = ctk.CTkLabel(opts, text="", font=theme.font(11), text_color=theme.MUTED)
        self.hint.pack(side="left", padx=(0, 18))
        ctk.CTkLabel(opts, text="Language", font=theme.font(13, "bold")).pack(side="left")
        self.lang_var = ctk.StringVar(value="Auto-detect")
        self.lang_menu = ctk.CTkOptionMenu(opts, values=list(LANGUAGES), variable=self.lang_var,
                                           width=130)
        self.lang_menu.pack(side="left", padx=(8, 18))
        self.extract_var = ctk.BooleanVar(value=True)
        self.extract_check = ctk.CTkCheckBox(opts, text="Extract .zip/.rar first",
                                             variable=self.extract_var)
        self.extract_check.pack(side="left")
        self._model_hint()

        run_row = ctk.CTkFrame(inner, fg_color="transparent")
        run_row.pack(fill="x", pady=(14, 0))
        self.run_button = ctk.CTkButton(run_row, text="Transcribe", height=40, width=150,
                                        font=theme.font(14, "bold"), command=self.start)
        self.run_button.pack(side="left")
        self.stop_button = ctk.CTkButton(run_row, text="Stop", height=40, width=80, state="disabled",
                                         fg_color="transparent", border_width=1,
                                         text_color=("#111827", "#e5e7eb"), command=self.stop)
        self.stop_button.pack(side="left", padx=(8, 0))
        self.progress = ctk.CTkProgressBar(run_row, height=10)
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True, padx=(16, 0))

        self.status = ctk.CTkLabel(self, text="Choose a folder and click \"Transcribe\".",
                                   anchor="w", text_color=theme.MUTED, font=theme.font(12))
        self.status.pack(fill="x", pady=(10, 4), **pad)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", pady=(10, 16), **pad)
        self.open_report = ctk.CTkButton(bottom, text="Open report (JSON)", state="disabled",
                                         fg_color="transparent", border_width=1,
                                         text_color=("#111827", "#e5e7eb"),
                                         command=lambda: theme.open_path(str(self.result.report_path)))
        self.open_report.pack(side="left")
        self.copy_button = ctk.CTkButton(bottom, text="Copy text", state="disabled",
                                         fg_color="transparent", border_width=1,
                                         text_color=("#111827", "#e5e7eb"), command=self.copy_text)
        self.copy_button.pack(side="left", padx=(8, 0))
        if not archives.RAR_AVAILABLE:
            ctk.CTkLabel(bottom, text="'rarfile' not installed: .rar files will be ignored",
                         font=theme.font(11), text_color=theme.WARN).pack(side="right")

        body = theme.card(self)
        body.pack(fill="both", expand=True, **pad)
        self.table = theme.results_table(body, [("file", "File", 380), ("duration", "Duration", 90),
                                                ("size", "Size (MB)", 90), ("status", "Status", 160)])
        self.table.configure(height=6)
        self.table.frame.pack(fill="x", padx=10, pady=(10, 6))
        self.table.bind("<<TreeviewSelect>>", self.show_selected)
        ctk.CTkLabel(body, text="Transcription of the selected file", font=theme.font(12, "bold"),
                     anchor="w").pack(fill="x", padx=12)
        self.text = ctk.CTkTextbox(body, height=150, font=theme.font(13), wrap="word")
        self.text.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.text.configure(state="disabled")

    # ---------- helpers ----------
    def _default_output(self, *_):
        if not self.output.get():
            self.output.var.set(self.source.get())

    def _model_hint(self):
        self.hint.configure(text=MODEL_HINTS.get(self.model_var.get(), ""))

    def set_text(self, value: str) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value)
        self.text.configure(state="disabled")

    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.run_button.configure(state=state, text="Working..." if busy else "Transcribe")
        self.stop_button.configure(state="normal" if busy else "disabled")
        for widget in (self.model_menu, self.lang_menu, self.extract_check):
            widget.configure(state=state)
        self.source.set_enabled(not busy)
        self.output.set_enabled(not busy)

    def warn(self, title: str, text: str) -> None:
        self.status.configure(text=f"Error: {text}")
        if not self.quiet:
            messagebox.showwarning(title, text)

    # ---------- actions ----------
    def start(self) -> None:
        source, output = self.source.get(), self.output.get()
        if not os.path.isdir(source):
            self.warn("Directory not found", "Choose a valid folder with the audio files.")
            return
        if not output:
            self.warn("Report folder missing", "Choose where to save the report.")
            return
        self.table.delete(*self.table.get_children())
        self.entries.clear()
        self.set_text("")
        self.progress.set(0)
        self.stop_event.clear()
        self.set_busy(True)
        model, language = self.model_var.get(), LANGUAGES[self.lang_var.get()]
        extract = self.extract_var.get()

        def work(post):
            return services.run(source, output, model_name=model, language=language,
                                extract=extract, log=lambda line: post("log", line),
                                progress=lambda *a: post("progress", a),
                                on_entry=lambda entry: post("entry", entry),
                                should_stop=self.stop_event.is_set)

        theme.BackgroundTask(self, work, self.on_message).start()

    def stop(self) -> None:
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self.status.configure(text="Stopping after the current file...")

    def on_message(self, kind: str, payload) -> None:
        if kind == "log":
            line = payload.strip()
            if line and not line.startswith("✅ Transcriptions saved"):
                self.status.configure(text=line)
        elif kind == "progress":
            stage, done, total, name = payload
            if stage == "loading":
                self.progress.configure(mode="indeterminate")
                self.progress.start()
                self.status.configure(text=f"Loading Whisper model \"{self.model_var.get()}\" "
                                      "(downloaded from the internet the first time)...")
            else:
                self.progress.stop()
                self.progress.configure(mode="determinate")
                self.progress.set(done / total if total else 1)
                if name:
                    self.status.configure(text=f"Transcribing {done + 1} of {total}: {name}")
        elif kind == "entry":
            ok = not is_error(payload["transcription"])
            iid = self.table.insert("", "end", values=(
                payload["file"], format_duration(payload["duration_seconds"]), payload["size_MB"],
                "Done" if ok else "Error"), tags=("ok" if ok else "bad",))
            self.entries[iid] = payload
            self.table.selection_set(iid)
            self.table.see(iid)
        elif kind == "error":
            self.progress.stop()
            self.set_busy(False)
            self.warn("Error", str(payload))
        elif kind == "done":
            self.progress.stop()
            self.progress.configure(mode="determinate")
            self.progress.set(1)
            self.result = payload
            self.set_busy(False)
            self.status.configure(text=f"Done: {len(payload.entries)} file(s) transcribed. "
                                  f"Report saved in {payload.report_path}")
            self.open_report.configure(state="normal")
            if not payload.entries and not self.quiet:
                messagebox.showinfo("No audio files", "No audio files were found in this folder.")

    def show_selected(self, _event=None) -> None:
        selected = self.table.selection()
        entry = self.entries.get(selected[0]) if selected else None
        self.set_text(entry["transcription"] if entry else "")
        self.copy_button.configure(state="normal" if entry else "disabled")

    def copy_text(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.text.get("1.0", "end").strip())
        self.status.configure(text="Transcription copied to the clipboard.")


def main(argv=None) -> int:
    """Open the window.

    ``--folder PATH`` / ``--output PATH`` / ``--model NAME`` fill in the
    form. ``--smoke-test`` is used by the build check: it opens and closes
    the window; with ``--folder`` it also transcribes and closes when done.
    """
    argv = sys.argv[1:] if argv is None else list(argv)
    app = App()
    exit_code = 0
    for flag, var in (("--folder", app.source.var), ("--output", app.output.var),
                      ("--model", app.model_var)):
        if flag in argv:
            var.set(argv[argv.index(flag) + 1])
    if "--smoke-test" in argv:
        app.quiet = True
        if "--folder" in argv:
            def wait_for_result():
                nonlocal exit_code
                if app.result is not None:
                    errors = sum(is_error(e["transcription"]) for e in app.result.entries)
                    exit_code = 1 if errors else 0
                    app.after(500, app.destroy)
                elif app.status.cget("text").startswith("Error"):
                    exit_code = 1
                    app.destroy()
                else:
                    app.after(300, wait_for_result)
            app.after(500, app.start)
            app.after(800, wait_for_result)
        else:
            app.after(1500, app.destroy)
    app.mainloop()
    return exit_code
