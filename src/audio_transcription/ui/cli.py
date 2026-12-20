"""Command line interface: same questions and messages as the original script."""

from __future__ import annotations

from pathlib import Path

from tqdm import tqdm

from .. import services
from ..adapters import archives, report


def main(ask=input) -> int:
    if not archives.RAR_AVAILABLE:
        print("⚠️ 'rarfile' module not installed. .rar files will be ignored.")
    base_dir = Path(ask("📂 Directory for analysis: ").strip()).resolve()
    if not base_dir.exists():
        print("❌ Directory not found.")
        return 1

    files = services.prepare(base_dir)
    bar = None

    def progress(stage, done, total, _name):
        nonlocal bar
        if stage == "transcribing":
            if bar is None:
                bar = tqdm(total=total, desc="📝 Transcribing")
            bar.n = done
            bar.refresh()

    results = services.transcribe_files(files, progress=progress)
    if bar:
        bar.close()

    output_folder = ask("📁 Where to save the transcription reports? ").strip()
    output_path = report.save_report(results, output_folder)
    print(f"\n✅ Transcriptions saved in: {output_path}")
    return 0
