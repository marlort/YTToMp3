"""Background download worker: sequential, non-blocking for the GUI."""
from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QThread, Signal

from config.settings import Settings
from core.downloader import DownloadFailure, YouTubeDownloader, friendly_error
from core.models import DownloadItem, ItemStatus
from utils.logger import get_logger

logger = get_logger()


class DownloadWorker(QThread):
    sig_item_started = Signal(str)
    sig_item_meta = Signal(str, str, float, str)
    sig_item_status = Signal(str, str)
    sig_item_progress = Signal(str, float, float, int, int)
    sig_item_finished = Signal(str, str, int, str, float, str)
    sig_item_failed = Signal(str, str, str, bool)
    sig_item_cancelled = Signal(str)
    sig_batch_done = Signal(int, int, int)
    sig_pause_state = Signal(bool, str)

    def __init__(
        self,
        items: list[DownloadItem],
        settings: Settings,
        ffmpeg_path: str = "",
        downloader_factory: Callable[..., Any] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.items = list(items)
        self.settings = settings
        self.ffmpeg_path = ffmpeg_path
        self.downloader_factory = downloader_factory or (
            lambda: YouTubeDownloader(settings, ffmpeg_path)
        )
        self._cancel_all = threading.Event()
        self._item_events: dict[str, threading.Event] = {
            item.id: threading.Event() for item in self.items
        }
        self._paused = threading.Event()
        self._success = 0
        self._failed = 0

    # ------------------------------------------------------------------
    # control API (called from GUI thread)
    def cancel_item(self, item_id: str) -> None:
        event = self._item_events.get(item_id)
        if event:
            event.set()

    def cancel_all(self) -> None:
        self._cancel_all.set()
        for event in self._item_events.values():
            event.set()
        # A pause gate must never keep the worker alive after a cancel.
        self._paused.clear()
        self.requestInterruption()
        self.sig_pause_state.emit(False, "กำลังยกเลิกทั้งหมด...")

    def set_paused(self, paused: bool) -> None:
        if paused:
            self._paused.set()
            self.sig_pause_state.emit(True, "จะหยุดหลังรายการปัจจุบันเสร็จ")
        else:
            self._paused.clear()
            self.sig_pause_state.emit(False, "กลับมาดาวน์โหลดต่อแล้ว")

    def is_paused(self) -> bool:
        return self._paused.is_set()

    # ------------------------------------------------------------------
    def run(self) -> None:  # noqa: C901 - orchestration loop
        total = len(self.items)
        downloader = None
        try:
            downloader = self.downloader_factory()
            for index, item in enumerate(self.items, start=1):
                if self._cancel_all.is_set() or self.isInterruptionRequested():
                    self._mark_cancelled(item)
                    continue
                event = self._item_events[item.id]
                if event.is_set() or item.status == ItemStatus.CANCELLED:
                    self._mark_cancelled(item)
                    continue

                # Check the per-item cancel flag *inside* the pause gate too.
                # Otherwise cancelling while paused leaves this loop spinning
                # forever and the GUI stays locked until the app is restarted.
                while self._paused.is_set() and not self._cancel_all.is_set():
                    if self.isInterruptionRequested() or event.is_set():
                        break
                    self.msleep(80)

                if self._cancel_all.is_set() or event.is_set():
                    self._mark_cancelled(item)
                    continue

                logger.info("Downloading [%d/%d] %s", index, total, item.url)
                self.sig_item_started.emit(item.id)
                self._set_status(item, ItemStatus.FETCHING)
                try:
                    result = downloader.download(
                        item,
                        cancel_event=event,
                        on_progress=lambda p, s, r, t, _id=item.id: self.sig_item_progress.emit(
                            _id, p, s, r, t
                        ),
                        on_status=lambda status, _id=item.id: self._set_status(
                            _id, _translate_status(status)
                        ),
                        on_info=lambda info, _id=item.id: self.sig_item_meta.emit(
                            _id, info.title, info.duration or 0.0, info.thumbnail
                        ),
                    )
                except DownloadFailure as exc:
                    if event.is_set() or self._cancel_all.is_set():
                        self._mark_cancelled(item)
                    else:
                        self._failed += 1
                        logger.error("Failed %s: %s", item.url, exc.detail or exc.message)
                        self.sig_item_failed.emit(
                            item.id, exc.message, exc.detail, exc.is_rights_error
                        )
                    continue
                except Exception as exc:  # noqa: BLE001 - worker boundary
                    failure = friendly_error(exc)
                    if event.is_set() or self._cancel_all.is_set():
                        self._mark_cancelled(item)
                    else:
                        self._failed += 1
                        logger.exception("Unexpected failure for %s", item.url)
                        self.sig_item_failed.emit(
                            item.id, failure.message, failure.detail, failure.is_rights_error
                        )
                    continue

                self._success += 1
                info = result.media_info
                self.sig_item_finished.emit(
                    item.id,
                    str(result.output_path),
                    result.size,
                    info.title,
                    info.duration or 0.0,
                    info.thumbnail,
                )
                logger.info("Completed %s -> %s", item.url, result.output_path)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Worker crashed")
            for item in self.items:
                if not item.is_terminal and not self._cancel_all.is_set():
                    self._failed += 1
                    self.sig_item_failed.emit(item.id, "ระบบดาวน์โหลดขัดข้อง", str(exc), False)
        finally:
            if downloader is not None and hasattr(downloader, "close"):
                try:
                    downloader.close()
                except Exception:  # noqa: BLE001
                    pass
            self.sig_batch_done.emit(self._success, self._failed, total)

    # ------------------------------------------------------------------
    def _mark_cancelled(self, item: DownloadItem) -> None:
        logger.info("Cancelled %s", item.url)
        self.sig_item_cancelled.emit(item.id)

    def _set_status(self, item: str | DownloadItem, status: ItemStatus) -> None:
        item_id = item if isinstance(item, str) else item.id
        self.sig_item_status.emit(item_id, status.value)


def _translate_status(value: str) -> ItemStatus:
    mapping = {
        "FETCHING": ItemStatus.FETCHING,
        "DOWNLOADING": ItemStatus.DOWNLOADING,
        "CONVERTING": ItemStatus.CONVERTING,
    }
    return mapping.get(value, ItemStatus.DOWNLOADING)
