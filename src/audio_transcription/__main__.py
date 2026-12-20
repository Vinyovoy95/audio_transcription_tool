"""``python -m audio_transcription`` opens the window; ``--cli`` keeps the old prompts."""

import sys


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--cli" in argv:
        from .ui.cli import main as cli_main
        return cli_main()
    from .ui.gui import main as gui_main
    return gui_main(argv)


if __name__ == "__main__":
    sys.exit(main())
