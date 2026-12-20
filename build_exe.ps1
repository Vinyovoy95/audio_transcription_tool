# Builds dist\AudioTranscriptionTool\AudioTranscriptionTool.exe (no console window)
# and a zip of that folder, ready to share.
# Run from the repository folder:  powershell -ExecutionPolicy Bypass -File build_exe.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv")) { python -m venv .venv }
.\.venv\Scripts\python -m pip install --upgrade pip
# CPU-only PyTorch is much smaller than the default build.
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest
# One folder (not one file): PyTorch is large and would make start-up very slow.
.\.venv\Scripts\pyinstaller --noconfirm --clean --onedir --windowed `
    --name AudioTranscriptionTool `
    --paths src `
    --collect-data customtkinter `
    --collect-data whisper `
    --collect-data imageio_ffmpeg `
    --collect-submodules tiktoken_ext `
    --exclude-module pytest --exclude-module _pytest `
    packaging\app_entry.py
Compress-Archive -Path dist\AudioTranscriptionTool -DestinationPath dist\AudioTranscriptionTool.zip -Force
Write-Host "Done: dist\AudioTranscriptionTool\AudioTranscriptionTool.exe (and dist\AudioTranscriptionTool.zip)"
