"""Extracting .zip and .rar archives found in the folder being analysed."""

from __future__ import annotations

import os
import zipfile
from typing import Callable

try:
    import rarfile
    RAR_AVAILABLE = True
except ImportError:  # .rar files are then ignored, as before
    rarfile = None
    RAR_AVAILABLE = False

Log = Callable[[str], None]


def extract_files(directory, log: Log = print) -> int:
    """Extract every archive next to itself (sub-folders included).

    Returns how many archives were extracted.
    """
    count = 0
    for root, _, files in os.walk(directory):
        for file in files:
            path = os.path.join(root, file)
            try:
                if file.endswith('.zip'):
                    with zipfile.ZipFile(path, 'r') as zip_ref:
                        zip_ref.extractall(root)
                    count += 1
                elif file.endswith('.rar') and RAR_AVAILABLE:
                    with rarfile.RarFile(path, 'r') as rar_ref:
                        rar_ref.extractall(root)
                    count += 1
            except Exception as e:
                log(f"[ERROR] Failed to extract {file}: {e}")
    return count
