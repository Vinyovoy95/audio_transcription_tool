"""The JSON report with metadata and transcriptions."""

from __future__ import annotations

import json
from pathlib import Path

from ..core.rules import report_file_name


def save_report(results: list[dict], output_folder, file_name: str | None = None) -> Path:
    output_folder = Path(output_folder).resolve()
    output_folder.mkdir(parents=True, exist_ok=True)
    output_path = output_folder / (file_name or report_file_name())
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=4)
    return output_path
