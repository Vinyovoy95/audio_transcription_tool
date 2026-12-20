"""Business rules of the transcription tool (no I/O).

Values are the same as in the original ``transcription.py``.
"""

from __future__ import annotations

from datetime import datetime

AUDIO_EXTENSIONS = ['.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg', '.caf', '.amr', '.opus']
ARCHIVE_EXTENSIONS = ('.zip', '.rar')

DEFAULT_MODEL = "base"   # "medium" or "large" give better quality but are slower
MODELS = ["tiny", "base", "small", "medium", "large"]

# Language choices shown in the window; None lets Whisper detect it.
LANGUAGES = {"Auto-detect": None, "Portuguese": "pt", "English": "en", "Spanish": "es"}

ERROR_PREFIX = "[ERROR] Transcription failed: "


def is_audio(file_name: str, extensions=None) -> bool:
    extensions = AUDIO_EXTENSIONS if extensions is None else extensions
    return any(file_name.lower().endswith(ext) for ext in extensions)


def report_file_name(now: datetime | None = None) -> str:
    now = now or datetime.now()
    return f"transcription_report_{now.strftime('%Y%m%d_%H%M%S')}.json"


def error_text(error: BaseException) -> str:
    return f"{ERROR_PREFIX}{error}"


def is_error(text: str) -> bool:
    return text.startswith(ERROR_PREFIX)


def format_duration(seconds: float) -> str:
    seconds = int(round(seconds or 0))
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
