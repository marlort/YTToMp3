"""Persistent download history (JSON)."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from core.models import DownloadItem


class HistoryStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        return data if isinstance(data, list) else []

    def add(self, item: DownloadItem) -> None:
        entries = self.load()
        entries.insert(0, item.to_history_dict())
        self._write(entries[:500])

    def add_many(self, items: list[DownloadItem]) -> None:
        entries = self.load()
        entries = [item.to_history_dict() for item in items] + entries
        self._write(entries[:500])

    def clear(self) -> None:
        self._write([])

    def _write(self, entries: list[dict[str, Any]]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(f".{int(time.time() * 1000)}.tmp")
        temp.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
        temp.replace(self.path)
