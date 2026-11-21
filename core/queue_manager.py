"""Queue state holder. Qt-independent so it can be unit tested directly."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from core.models import DownloadItem, ItemStatus
from utils.validators import ValidationResult, validate_url


@dataclass
class AddResult:
    added: list[DownloadItem] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)


class QueueManager:
    """Maintains download items in insertion order and notifies observers."""

    def __init__(self) -> None:
        self._items: list[DownloadItem] = []
        self._listeners: list[Callable[[str, Any], None]] = []

    # ------------------------------------------------------------------
    # observation
    def subscribe(self, listener: Callable[[str, Any], None]) -> None:
        if listener not in self._listeners:
            self._listeners.append(listener)

    def unsubscribe(self, listener: Callable[[str, Any], None]) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    def _emit(self, event: str, payload: Any = None) -> None:
        for listener in list(self._listeners):
            listener(event, payload)

    # ------------------------------------------------------------------
    # queries
    def items(self) -> list[DownloadItem]:
        return list(self._items)

    def count(self) -> int:
        return len(self._items)

    def get(self, item_id: str) -> DownloadItem | None:
        return next((item for item in self._items if item.id == item_id), None)

    def find_by_url(self, url: str) -> DownloadItem | None:
        normalized = validate_url(url).url or str(url).strip()
        return next((i for i in self._items if i.url == normalized), None)

    def eligible_items(self) -> list[DownloadItem]:
        """Items that can be sent to the download worker."""
        return [
            i
            for i in self._items
            if i.status in {ItemStatus.WAITING, ItemStatus.FAILED, ItemStatus.CANCELLED}
        ]

    # ------------------------------------------------------------------
    # mutation
    def add_urls(self, urls: Iterable[str]) -> AddResult:
        result = AddResult()
        for raw in urls:
            validation = validate_url(raw)
            if not validation.valid:
                result.rejected.append((str(raw), validation.reason))
                continue
            if self.find_by_url(validation.url):
                result.rejected.append((str(raw), "URL นี้ซ้ำกับรายการที่มีอยู่แล้ว"))
                continue
            item = DownloadItem(url=validation.url, title=validation.url)
            self._items.append(item)
            result.added.append(item)
        if result.added:
            self._emit("items_changed", self.items())
        return result

    def add_validated(self, validation: ValidationResult) -> DownloadItem | None:
        """Add an already validated URL. Returns None when duplicated/invalid."""
        if not validation.valid or self.find_by_url(validation.url):
            return None
        item = DownloadItem(url=validation.url, title=validation.url)
        self._items.append(item)
        self._emit("items_changed", self.items())
        return item

    def remove(self, item_id: str) -> DownloadItem | None:
        item = self.get(item_id)
        if item is None:
            return None
        self._items.remove(item)
        self._emit("item_removed", item_id)
        self._emit("items_changed", self.items())
        return item

    def clear(self) -> None:
        if not self._items:
            return
        self._items.clear()
        self._emit("items_changed", self.items())

    def replace_url(self, item_id: str, url: str) -> DownloadItem | None:
        """Update the URL of an existing item, preserving its place in queue."""
        item = self.get(item_id)
        validation = validate_url(url)
        if item is None or not validation.valid:
            return None
        duplicate = self.find_by_url(validation.url)
        if duplicate is not None and duplicate.id != item_id:
            return None
        item.url = validation.url
        item.title = validation.url
        item.status = ItemStatus.WAITING
        item.error = ""
        item.error_detail = ""
        item.progress = 0.0
        self._emit("item_updated", item)
        return item

    def update(self, item_id: str, **fields: Any) -> DownloadItem | None:
        item = self.get(item_id)
        if item is None:
            return None
        for key, value in fields.items():
            if hasattr(item, key):
                setattr(item, key, value)
        self._emit("item_updated", item)
        return item

    def ordered_items(self) -> list[DownloadItem]:
        return list(self._items)
