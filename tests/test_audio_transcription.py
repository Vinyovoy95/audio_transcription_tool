import json
import os
import shutil
import wave
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from audio_transcription import services
from audio_transcription.adapters import archives, media, report, transcriber
from audio_transcription.core import rules


def make_wav(path, seconds=1.0, rate=8000):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))


class FakeTranscriber:
    created = []

    def __init__(self, model_name, language):
        self.model_name, self.language = model_name, language
        FakeTranscriber.created.append(self)

    def transcribe(self, path):
        if "broken" in path.name:
            return rules.error_text(RuntimeError("bad audio"))
        return f"text of {path.name}"


# ---------- core ----------

def test_audio_extensions_match_original():
    assert rules.AUDIO_EXTENSIONS == ['.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg',
                                      '.caf', '.amr', '.opus']
    assert rules.is_audio("A.MP3") and rules.is_audio("b.opus")
    assert not rules.is_audio("c.txt") and not rules.is_audio("d.mp4")


def test_report_file_name_format():
    assert rules.report_file_name(datetime(2025, 4, 28, 15, 42, 30)) == \
        "transcription_report_20250428_154230.json"


def test_error_text_and_duration_format():
    assert rules.error_text(ValueError("x")) == "[ERROR] Transcription failed: x"
    assert rules.is_error("[ERROR] Transcription failed: x")
    assert rules.format_duration(65.4) == "1:05" and rules.format_duration(3725) == "1:02:05"
    assert rules.format_duration(0) == "0:00"


# ---------- adapters ----------

def test_extract_zip_next_to_itself(tmp_path):
    make_wav(tmp_path / "src" / "inside.wav")
    sub = tmp_path / "data" / "sub"
    sub.mkdir(parents=True)
    with zipfile.ZipFile(sub / "pack.zip", "w") as z:
        z.write(tmp_path / "src" / "inside.wav", "inside.wav")
    (sub / "bad.zip").write_bytes(b"not a zip")
    logs = []
    assert archives.extract_files(tmp_path / "data", logs.append) == 1
    assert (sub / "inside.wav").is_file()
    assert logs and logs[0].startswith("[ERROR] Failed to extract bad.zip")


def test_find_audio_files_recursive(tmp_path):
    make_wav(tmp_path / "a.wav")
    make_wav(tmp_path / "x" / "B.WAV")
    (tmp_path / "x" / "note.txt").write_text("no")
    names = sorted(p.name for p in media.find_audio_files(tmp_path))
    assert names == ["B.WAV", "a.wav"]


def test_collect_metadata_fields(tmp_path):
    path = tmp_path / "a.wav"
    make_wav(path, seconds=2)
    meta = media.collect_metadata(path, duration_reader=lambda p: 2.0)
    assert list(meta) == ["file", "path", "size_MB", "duration_seconds", "modification_date"]
    assert meta["file"] == "a.wav" and meta["duration_seconds"] == 2.0
    assert meta["path"] == str(path.resolve()) and meta["size_MB"] == 0.03


def test_duration_unreadable_is_zero(tmp_path):
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"nothing")
    assert media.audio_duration(bad) == 0


def test_ffmpeg_is_available_and_reads_duration(tmp_path):
    if not media.ensure_ffmpeg():
        pytest.skip("no ffmpeg available")
    assert shutil.which("ffmpeg")
    path = tmp_path / "a.wav"
    make_wav(path, seconds=3)
    assert media.audio_duration(path) == pytest.approx(3.0, abs=0.05)


def test_transcribe_audio_returns_text_or_error():
    class Model:
        def transcribe(self, path, **options):
            if path.endswith("bad.wav"):
                raise RuntimeError("boom")
            return {"text": f"  hello {options.get('language')} "}
    assert transcriber.transcribe_audio(Model(), Path("ok.wav")) == "hello None"
    assert transcriber.transcribe_audio(Model(), Path("ok.wav"), "pt") == "hello pt"
    assert transcriber.transcribe_audio(Model(), Path("bad.wav")) == \
        "[ERROR] Transcription failed: boom"


def test_save_report_creates_folder(tmp_path):
    out = report.save_report([{"file": "á.wav"}], tmp_path / "new" / "dir", "r.json")
    assert out.name == "r.json"
    assert "á.wav" in out.read_text(encoding="utf-8")   # ensure_ascii=False, like before


# ---------- full pipeline ----------

def test_run_end_to_end_with_fake_whisper(tmp_path):
    data = tmp_path / "data"
    make_wav(data / "one.wav")
    make_wav(tmp_path / "tmp" / "two.wav")
    make_wav(data / "broken.wav")
    with zipfile.ZipFile(data / "archive.zip", "w") as z:
        z.write(tmp_path / "tmp" / "two.wav", "two.wav")
    FakeTranscriber.created.clear()
    stages, entries = [], []
    result = services.run(data, tmp_path / "out", model_name="small", language="pt",
                          log=lambda _: None, progress=lambda *a: stages.append(a),
                          transcriber_factory=FakeTranscriber, on_entry=entries.append)

    assert len(FakeTranscriber.created) == 1     # model loaded only once
    assert (FakeTranscriber.created[0].model_name, FakeTranscriber.created[0].language) == ("small", "pt")
    saved = json.loads(result.report_path.read_text(encoding="utf-8"))
    by_name = {e["file"]: e for e in saved}
    assert set(by_name) == {"one.wav", "two.wav", "broken.wav"}
    assert by_name["one.wav"]["transcription"] == "text of one.wav"
    assert rules.is_error(by_name["broken.wav"]["transcription"])
    assert list(by_name["one.wav"]) == ["file", "path", "size_MB", "duration_seconds",
                                        "modification_date", "transcription"]
    assert result.report_path.parent == (tmp_path / "out").resolve()
    assert result.report_path.name.startswith("transcription_report_")
    assert stages[0][0] == "loading" and stages[-1] == ("transcribing", 3, 3, "")
    assert len(entries) == 3


def test_run_without_extraction_ignores_archives(tmp_path):
    make_wav(tmp_path / "tmp" / "two.wav")
    data = tmp_path / "data"
    data.mkdir()
    with zipfile.ZipFile(data / "archive.zip", "w") as z:
        z.write(tmp_path / "tmp" / "two.wav", "two.wav")
    result = services.run(data, tmp_path / "out", extract=False, log=lambda _: None,
                          transcriber_factory=FakeTranscriber)
    assert result.entries == [] and not (data / "two.wav").exists()


def test_stop_request_ends_early(tmp_path):
    for n in range(3):
        make_wav(tmp_path / f"{n}.wav")
    calls = {"n": 0}

    def should_stop():
        calls["n"] += 1
        return calls["n"] > 1
    entries = services.transcribe_files(media.find_audio_files(tmp_path), log=lambda _: None,
                                        transcriber_factory=FakeTranscriber, should_stop=should_stop)
    assert len(entries) == 1


def test_empty_folder_still_writes_report(tmp_path):
    result = services.run(tmp_path, tmp_path, log=lambda _: None,
                          transcriber_factory=FakeTranscriber)
    assert json.loads(result.report_path.read_text(encoding="utf-8")) == []


def test_cli_asks_the_original_questions(tmp_path, monkeypatch, capsys):
    from audio_transcription.ui import cli
    make_wav(tmp_path / "a.wav")
    monkeypatch.setattr(services, "_whisper_factory", FakeTranscriber)
    answers = iter([str(tmp_path), str(tmp_path / "reports")])
    questions = []

    def ask(q):
        questions.append(q)
        return next(answers)
    assert cli.main(ask) == 0
    assert questions == ["📂 Directory for analysis: ", "📁 Where to save the transcription reports? "]
    assert "✅ Transcriptions saved in:" in capsys.readouterr().out
    assert len(os.listdir(tmp_path / "reports")) == 1


def test_gui_opens_and_closes():
    tk = pytest.importorskip("tkinter")
    try:
        from audio_transcription.ui.gui import App
        app = App()
    except tk.TclError as e:
        pytest.skip(str(e))
    app.update()
    assert app.title().startswith("Audio Transcription Tool")
    app.source.var.set("C:\\x")
    assert app.output.get() == "C:\\x"     # report folder defaults to the audio folder
    app.destroy()
