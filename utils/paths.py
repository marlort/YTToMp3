"""File system helpers used by the core layer."""
from __future__ import annotations

import re
from pathlib import Path

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize_filename(name: str, fallback: str = "audio") -> str:
    """Convert a media title into a safe Windows filename (without extension)."""
    cleaned = INVALID_FILENAME_CHARS.sub(" ", str(name or "")).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if cleaned.lower() in {"con", "prn", "aux", "nul"} or re.match(
        r"^(com|lpt)[1-9]$", cleaned, re.I
    ):
        cleaned = f"_{cleaned}"
    return (cleaned or fallback)[:120].rstrip(" .")


def unique_path(directory: str | Path, base_name: str, suffix: str = ".mp3") -> Path:
    """Return a non-existing target path, adding (1), (2), ... when needed."""
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    stem = sanitize_filename(base_name)
    candidate = folder / f"{stem}{suffix}"
    counter = 1
    while candidate.exists():
        candidate = folder / f"{stem} ({counter}){suffix}"
        counter += 1
        if counter > 10000:  # defensive guard
            raise RuntimeError("Cannot find an available output filename")
    return candidate
