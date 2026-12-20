# Audio Transcription Tool

## Overview

The **Audio Transcription Tool** transcribes audio files automatically with OpenAI's Whisper model, running locally on your computer. It is designed for operational use: it processes large audio datasets, collects metadata and saves everything in a single, structured JSON report.

Ideal for forensic analysts, researchers and professionals who need reliable speech-to-text across many audio formats.

Since version 2.0 it has a **graphical window** and a **ready-to-use Windows program (.exe)**. The original command-line mode still works.

![Window](docs/screenshot.png)

## Features

- **Compressed file extraction**: `.zip` and `.rar` archives are extracted automatically (`.rar` needs the `rarfile` module and an unrar tool on the computer).
- **Recursive audio search** in folders and sub-folders.
- **Automatic transcription** with Whisper. Supported extensions: `.mp3`, `.wav`, `.m4a`, `.aac`, `.flac`, `.ogg`, `.caf`, `.amr`, `.opus`.
- **Metadata**: file size, audio duration and last modification date.
- **Consolidated JSON report** with metadata and transcribed text.
- **Window**: choose folders, Whisper model and language, follow the progress, read and copy each transcription, stop at any time.

## Using the program (Windows)

1. Download or build the `AudioTranscriptionTool` folder (see [Building the .exe](#building-the-exe)). Keep the whole folder together; the program is `AudioTranscriptionTool.exe` inside it.
2. Double-click `AudioTranscriptionTool.exe`.
3. **Folder with the audio files**: the folder to analyse (archives inside it are extracted next to themselves).
4. **Where to save the report**: by default, the same folder.
5. Choose the **Model** (`base` is the default; `small`, `medium` and `large` are more accurate but slower) and the **Language** (*Auto-detect* or a fixed language, which helps with short recordings).
6. Click **Transcribe**. Click a file in the table to read its transcription; **Copy text** copies it and **Open report (JSON)** opens the report.

Notes:

- The first time a model is used, Whisper downloads it from the internet (`base` ≈ 140 MB, `large` ≈ 3 GB) and keeps it in `%USERPROFILE%\.cache\whisper`. After that it works offline.
- Transcription runs on the processor (CPU). Expect roughly a few seconds per minute of audio with `base`; larger models are much slower.
- `ffmpeg` is included, nothing else needs to be installed.
- Windows SmartScreen may warn the first time because the program is not digitally signed: click *More info → Run anyway*.

### Como usar (português)

1. Abra a pasta `AudioTranscriptionTool` e dê dois cliques em `AudioTranscriptionTool.exe` (mantenha a pasta inteira junta).
2. Em **Folder with the audio files**, escolha a pasta com os áudios (arquivos `.zip` e `.rar` dentro dela são extraídos).
3. Em **Where to save the report**, escolha onde salvar o relatório (por padrão, a mesma pasta).
4. Em **Language**, escolha **Portuguese** se todos os áudios forem em português; isso melhora o resultado.
5. Clique em **Transcribe**. Clique em um arquivo da tabela para ler o texto; **Copy text** copia o texto.
6. Na primeira vez, o programa baixa o modelo do Whisper da internet (cerca de 140 MB). Depois funciona sem internet.

## Example output

Each entry in the JSON report has this structure:

```json
{
  "file": "example_audio.m4a",
  "path": "C:/Users/Example/Path/example_audio.m4a",
  "size_MB": 1.25,
  "duration_seconds": 120.5,
  "modification_date": "2025-04-28T15:42:30",
  "transcription": "Hello, this is the content transcribed from the audio file."
}
```

If a file cannot be transcribed, `transcription` contains `[ERROR] Transcription failed: <reason>`. The report is named `transcription_report_YYYYMMDD_HHMMSS.json`.

## Running from the source code

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Vinyovoy95/audio_transcription_tool.git
cd audio_transcription_tool
python -m venv .venv
.venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu   # optional: smaller CPU-only PyTorch
pip install -e .
```

- Graphical window: `audio-transcription-gui` (or `python -m audio_transcription`)
- Original command-line questions: `python transcription.py` (or `audio-transcription`)

## Building the .exe

On Windows, from the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

The script creates a `.venv`, installs a CPU-only PyTorch and the other dependencies, runs the tests and calls PyInstaller. The result is the folder `dist\AudioTranscriptionTool\` (with `AudioTranscriptionTool.exe` inside) and the same folder zipped as `dist\AudioTranscriptionTool.zip`. It is large (about 700 MB unzipped) because PyTorch, which Whisper needs, is bundled.

To check a build without clicking anything:

```powershell
dist\AudioTranscriptionTool\AudioTranscriptionTool.exe --smoke-test                       # opens and closes the window
dist\AudioTranscriptionTool\AudioTranscriptionTool.exe --smoke-test --folder C:\audios    # also transcribes the folder
```

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests create short `.wav` files and replace Whisper with a fake, so they are fast and do not download any model.

## Project structure (modular monolith)

```
src/audio_transcription/
├── core/rules.py          # rules only: extensions, models, report name, error text
├── adapters/              # input and output
│   ├── archives.py        #   .zip / .rar extraction
│   ├── media.py           #   find audio files, ffmpeg, duration, metadata
│   ├── transcriber.py     #   Whisper
│   └── report.py          #   JSON report
├── services.py            # the transcription steps, shared by the window and the CLI
└── ui/
    ├── gui.py             # graphical window (CustomTkinter)
    ├── theme.py           # colours and shared widgets
    └── cli.py             # original command-line questions
```

Each layer only depends on the layers below it: `ui` → `services` → `adapters` → `core`.

## Changes in version 2.0

- Code reorganised into the package above; the JSON report format is unchanged.
- New graphical window and Windows `.exe`, with model and language choice and a Stop button.
- `ffmpeg` is now provided by the `imageio-ffmpeg` package, so it no longer has to be installed separately; audio duration is read with it when `ffprobe` is not available (before, it was reported as `0`).
- Fixed: the script ran twice (`main()` was called two times).
- Fixed: `requirements.txt` listed `whisper`, which is a different package; it is now `openai-whisper`.
- The README example used Portuguese field names; it now shows the real ones.

## License

MIT License.
