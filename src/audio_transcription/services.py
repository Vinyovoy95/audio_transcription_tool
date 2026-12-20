"""Use cases: the transcription steps, shared by the window and the CLI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from .adapters import archives, media, report
from .core.rules import DEFAULT_MODEL

Log = Callable[[str], None]
# progress(stage, done, total, current file name)
Progress = Callable[[str, int, int, str], None]


@dataclass
class TranscriptionResult:
    entries: list[dict] = field(default_factory=list)
    report_path: Optional[Path] = None


def _whisper_factory(model_name: str, language: str | None):
    from .adapters.transcriber import WhisperTranscriber
    return WhisperTranscriber(model_name, language)


def prepare(base_dir, extract: bool = True, log: Log = print) -> list[Path]:
    """Steps 1-2: extract archives, then list the audio files."""
    if extract:
        log("🔍 Extracting files...")
        archives.extract_files(base_dir, log)
    log("🎧 Searching for audio files...")
    files = media.find_audio_files(base_dir)
    log(f"✅ {len(files)} audio files found.")
    return files


def transcribe_files(files: list[Path], model_name: str = DEFAULT_MODEL, language: str | None = None,
                     log: Log = print, progress: Optional[Progress] = None,
                     transcriber_factory=None,
                     on_entry: Optional[Callable[[dict], None]] = None,
                     should_stop: Callable[[], bool] = lambda: False) -> list[dict]:
    """Steps 3-4: load Whisper once, then transcribe each file."""
    if not files:
        return []
    log("🚀 Loading Whisper model...")
    if progress:
        progress("loading", 0, len(files), "")
    media.ensure_ffmpeg()
    transcriber = (transcriber_factory or _whisper_factory)(model_name, language)
    results = []
    for i, audio_path in enumerate(files):
        if should_stop():
            log("⏹ Stopped by the user.")
            break
        if progress:
            progress("transcribing", i, len(files), audio_path.name)
        metadata = media.collect_metadata(audio_path)
        metadata["transcription"] = transcriber.transcribe(audio_path)
        results.append(metadata)
        if on_entry:
            on_entry(metadata)
    if progress:
        progress("transcribing", len(results), len(files), "")
    return results


def run(base_dir, output_folder, model_name: str = DEFAULT_MODEL, language: str | None = None,
        extract: bool = True, log: Log = print, progress: Optional[Progress] = None,
        transcriber_factory=None, on_entry=None,
        should_stop: Callable[[], bool] = lambda: False) -> TranscriptionResult:
    """Full pipeline: extract, find, transcribe and save the JSON report."""
    base_dir = Path(base_dir).resolve()
    files = prepare(base_dir, extract, log)
    outcome = TranscriptionResult()
    outcome.entries = transcribe_files(files, model_name, language, log, progress,
                                       transcriber_factory, on_entry, should_stop)
    outcome.report_path = report.save_report(outcome.entries, output_folder)
    log(f"\n✅ Transcriptions saved in: {outcome.report_path}")
    return outcome
