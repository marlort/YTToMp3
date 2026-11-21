"""Data model for a single download item."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum


class ItemStatus(str, Enum):
    WAITING = "Waiting"
    FETCHING = "Fetching Information"
    DOWNLOADING = "Downloading"
    CONVERTING = "Converting"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"

    @property
    def label(self) -> str:
        labels = {
            ItemStatus.WAITING: "รอคิว",
            ItemStatus.FETCHING: "กำลังหาข้อมูล",
            ItemStatus.DOWNLOADING: "กำลังดาวน์โหลด",
            ItemStatus.CONVERTING: "กำลังแปลง MP3",
            ItemStatus.COMPLETED: "เสร็จสมบูรณ์",
            ItemStatus.FAILED: "ล้มเหลว",
            ItemStatus.CANCELLED: "ยกเลิกแล้ว",
        }
        return labels[self]


@dataclass
class DownloadItem:
    url: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    title: str = ""
    thumbnail_url: str = ""
    duration: float | None = None
    status: ItemStatus = ItemStatus.WAITING
    progress: float = 0.0
    speed: float = 0.0
    bytes_received: int = 0
    bytes_total: int = 0
    size: int | None = None
    output_path: str = ""
    error: str = ""
    error_detail: str = ""
    is_rights_error: bool = False
    added_at: float = field(default_factory=time.time)
    finished_at: float | None = None

    @property
    def is_terminal(self) -> bool:
        return self.status in {
            ItemStatus.COMPLETED,
            ItemStatus.FAILED,
            ItemStatus.CANCELLED,
        }

    def to_history_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title or self.url,
            "url": self.url,
            "status": self.status.value,
            "output_path": self.output_path,
            "error": self.error,
            "finished_at": self.finished_at or time.time(),
            "size": self.size,
        }
