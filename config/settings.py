"""Application settings persistence (JSON based, Qt independent)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

APP_NAME = "YouTube Audio Downloader"

VALID_QUALITIES = (128, 192, 256, 320)
DEFAULT_QUALITY = 192


def app_data_dir() -> Path:
    """Return the writable application data directory."""
    if os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / APP_NAME
    if os.name == "posix":
        return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_NAME
    return Path(tempfile.gettempdir()) / APP_NAME


def default_settings_path() -> Path:
    return app_data_dir() / "settings.json"


def bundle_root() -> Path:
    """Return a writable root: next to the .exe when frozen, project root otherwise."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def default_output_dir() -> Path:
    return bundle_root() / "output"


def default_history_path() -> Path:
    return app_data_dir() / "history.json"


def default_log_dir() -> Path:
    return bundle_root() / "logs"


@dataclass
class Settings:
    output_dir: str = field(default_factory=lambda: str(default_output_dir()))
    quality: int = DEFAULT_QUALITY
    output_format: str = "mp3"
    ffmpeg_path: str = ""
    notifications: bool = True
    max_concurrent: int = 1  # sequential by default
    history_path: str = field(default_factory=lambda: str(default_history_path()))
    last_output_file: str = ""
    theme: str = "dark"

    def __post_init__(self) -> None:
        self.quality = self.normalize_quality(self.quality)
        self.max_concurrent = 1  # engine currently guarantees sequential downloads
        self.output_format = "mp3"
        self.theme = "light" if str(self.theme).strip().lower() == "light" else "dark"

    @staticmethod
    def normalize_quality(value: Any) -> int:
        try:
            quality = int(value)
        except (TypeError, ValueError):
            return DEFAULT_QUALITY
        return quality if quality in VALID_QUALITIES else DEFAULT_QUALITY

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Settings":
        target = Path(path) if path else default_settings_path()
        if not target.exists():
            return cls()
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        if not isinstance(payload, dict):
            return cls()
        known = {f: payload[f] for f in cls.__dataclass_fields__ if f in payload}
        return cls(**known)

    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path) if path else default_settings_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return target

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
