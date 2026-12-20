"""Audio files on disk: finding them, ffmpeg, duration and metadata."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from ..core.rules import is_audio

_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0   # hide console windows


def find_audio_files(directory, extensions=None) -> list[Path]:
    audio_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if is_audio(file, extensions):
                audio_files.append(Path(root) / file)
    return audio_files


def ensure_ffmpeg() -> str | None:
    """Make sure an ``ffmpeg`` command exists (Whisper needs it).

    Uses the ffmpeg already installed on the computer if there is one;
    otherwise the copy shipped with the ``imageio-ffmpeg`` package is made
    available as ``ffmpeg.exe`` and added to PATH for this program only.
    Returns the path of ffmpeg, or None if none could be found.
    """
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        bundled = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None
    bin_dir = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AudioTranscriptionTool" / "bin"
    target = bin_dir / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    try:
        if not target.exists() or target.stat().st_size != Path(bundled).stat().st_size:
            bin_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(bundled, target)
    except OSError:
        return None
    os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
    return str(target)


def _duration_with_pydub(path: Path) -> float:
    from pydub.utils import mediainfo   # needs ffprobe
    info = mediainfo(str(path))
    return float(info['duration']) if 'duration' in info else 0


def _duration_with_ffmpeg(path: Path) -> float:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return 0
    out = subprocess.run([ffmpeg, "-hide_banner", "-i", str(path)], capture_output=True,
                         text=True, encoding="utf-8", errors="replace",
                         creationflags=_NO_WINDOW).stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0


def audio_duration(path: Path) -> float:
    """Length in seconds (0 if it cannot be read)."""
    for reader in (_duration_with_pydub, _duration_with_ffmpeg):
        try:
            duration = reader(path)
            if duration:
                return duration
        except Exception:
            pass
    return 0


def collect_metadata(audio_path: Path, duration_reader=audio_duration) -> dict:
    duration = duration_reader(audio_path)
    stat = audio_path.stat()
    return {
        "file": audio_path.name,
        "path": str(audio_path.resolve()),
        "size_MB": round(stat.st_size / (1024 * 1024), 2),
        "duration_seconds": duration,
        "modification_date": datetime.fromtimestamp(stat.st_mtime).isoformat()
    }
