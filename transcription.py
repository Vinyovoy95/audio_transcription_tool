"""Old entry point, kept so ``python transcription.py`` still works.

The code now lives in the ``src/audio_transcription`` package. This asks
the same questions as before in the terminal; use
``python -m audio_transcription`` (or the .exe) for the graphical window.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from audio_transcription.ui.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
