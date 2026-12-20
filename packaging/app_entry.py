"""Entry script used by PyInstaller to build the .exe (opens the window)."""

import sys

from audio_transcription.ui.gui import main

if __name__ == "__main__":
    sys.exit(main())
