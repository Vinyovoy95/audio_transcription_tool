"""Speech to text with OpenAI Whisper (runs locally, on the processor)."""

from __future__ import annotations

from pathlib import Path

from ..core.rules import DEFAULT_MODEL, error_text


class WhisperTranscriber:
    """Loads a Whisper model once and transcribes files with it.

    The first time a model is used, Whisper downloads it (``base`` is about
    140 MB) to the user's ``.cache/whisper`` folder.
    """

    def __init__(self, model_name: str = DEFAULT_MODEL, language: str | None = None):
        import whisper
        _hide_ffmpeg_windows()
        self.model = whisper.load_model(model_name)
        self.language = language

    def transcribe(self, audio_path: Path) -> str:
        return transcribe_audio(self.model, audio_path, self.language)


def _hide_ffmpeg_windows() -> None:
    """Whisper starts ffmpeg for every file; on Windows, without this, a black
    console window would flash each time when running as a windowed .exe."""
    import functools
    import subprocess
    import sys

    import whisper.audio
    if sys.platform == "win32" and not getattr(whisper.audio.run, "_hidden", False):
        hidden = functools.partial(subprocess.run, creationflags=0x08000000)
        hidden._hidden = True
        whisper.audio.run = hidden


def transcribe_audio(model, audio_path, language: str | None = None) -> str:
    try:
        options = {"language": language} if language else {}
        result = model.transcribe(str(audio_path), **options)
        return result.get("text", "").strip()
    except Exception as e:
        return error_text(e)
