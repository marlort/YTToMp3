"""Main application window wiring UI, queue and download worker together."""
from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QUrl, Qt, Slot
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from core.audio_converter import find_ffmpeg
from core.history import HistoryStore
from core.models import ItemStatus
from core.queue_manager import QueueManager
from ui.download_queue import DownloadQueuePanel
from ui.history_panel import HistoryPanel
from ui.icons import make_app_icon
from ui.settings_dialog import SettingsDialog
from ui.url_input import UrlInputPanel
from utils.logger import get_logger
from workers.download_worker import DownloadWorker

logger = get_logger()


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings | None = None, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings or Settings.load()
        self.setWindowTitle("YouTube Audio Batch Downloader")
        self.setMinimumSize(1080, 700)
        self.resize(1280, 820)

        self.app_icon = QIcon(make_app_icon(128))
        self.setWindowIcon(self.app_icon)
        self.queue = QueueManager()
        self.queue.subscribe(self._on_queue_event)
        self.history = HistoryStore(self.settings.history_path)
        self.ffmpeg_path = find_ffmpeg(self.settings.ffmpeg_path)
        self._worker: DownloadWorker | None = None
        self._batch_ids: list[str] = []
        self._terminal_seen: set[str] = set()
        self._cancelling = False

        self._build_ui()
        self._build_tray()
        self._update_actions()

        if not self.ffmpeg_path:
            self._notify(
                "ไม่พบ FFmpeg กรุณาติดตั้งหรือระบุตำแหน่งใน Settings", "error"
            )
        else:
            self._notify("ตรวจสอบ FFmpeg แล้ว: พร้อมใช้งาน", "info")

    # ------------------------------------------------------------------
    # UI construction
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 12, 16, 10)
        root.setSpacing(10)

        # header
        header = QFrame()
        header.setObjectName("panel")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 10, 14, 10)
        icon_label = QLabel()
        icon_label.setPixmap(make_app_icon(52))
        header_layout.addWidget(icon_label)
        titles = QVBoxLayout()
        title = QLabel("YouTube Audio Batch Downloader")
        title.setObjectName("appTitle")
        subtitle = QLabel("ดาวน์โหลดเสียงเป็น MP3 แบบหลายรายการ · รองรับเฉพาะเนื้อหาที่อนุญาต")
        subtitle.setObjectName("appSubtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header_layout.addLayout(titles)
        header_layout.addStretch()
        self.ffmpeg_badge = QLabel()
        self._update_ffmpeg_badge()
        header_layout.addWidget(self.ffmpeg_badge)
        settings_button = QPushButton("⚙ Settings")
        settings_button.clicked.connect(self.open_settings)
        header_layout.addWidget(settings_button)
        root.addWidget(header)

        self.notice_label = QLabel("")
        self.notice_label.setObjectName("noticeInfo")
        self.notice_label.setMinimumHeight(20)
        root.addWidget(self.notice_label)

        # Two-column workspace: URLs + download controls on the left,
        # queue/history on the right.
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)

        left = QWidget()
        left.setMinimumWidth(360)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        left_layout.setSpacing(9)

        left_title = QLabel("1 · ใส่ลิงก์และเริ่มดาวน์โหลด")
        left_title.setObjectName("sectionTitle")
        left_layout.addWidget(left_title)

        self.url_panel = UrlInputPanel(self.queue)
        self.url_panel.notice.connect(self._notify)
        left_layout.addWidget(self.url_panel)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.single_button = QPushButton("▶ Download Single")
        self.single_button.setObjectName("primary")
        self.single_button.setToolTip("ใช้ได้เมื่อมี URL เพียง 1 รายการ")
        self.single_button.clicked.connect(lambda: self.start_download(single=True))
        self.all_button = QPushButton("⏬ Download All")
        self.all_button.setObjectName("success")
        self.all_button.setToolTip("ดาวน์โหลดทุก URL ตามลำดับคิว")
        self.all_button.clicked.connect(lambda: self.start_download(single=False))
        actions.addWidget(self.single_button, 1)
        actions.addWidget(self.all_button, 1)
        left_layout.addLayout(actions)

        self.left_hint = QLabel(
            "ปุ่ม Download Single จะเป็นสีฟ้าและกดได้เมื่อมีลิงก์เดียว\n"
            "หากมีหลายลิงก์จะจางและกดไม่ได้ ให้ใช้ Download All แทน"
        )
        self.left_hint.setObjectName("hint")
        self.left_hint.setWordWrap(True)
        left_layout.addWidget(self.left_hint)
        left_layout.addStretch()
        splitter.addWidget(left)

        right = QWidget()
        right.setMinimumWidth(430)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.setSpacing(9)

        right_title = QLabel("2 · ติดตามสถานะและประวัติ")
        right_title.setObjectName("sectionTitle")
        right_layout.addWidget(right_title)

        self.tabs = QTabWidget()
        self.queue_panel = DownloadQueuePanel()
        self.queue_panel.cancelItemRequested.connect(self.cancel_item)
        self.queue_panel.cancelAllRequested.connect(self.cancel_all)
        self.queue_panel.pauseToggled.connect(self.set_paused)
        self.queue_panel.openOutputRequested.connect(self.open_output_folder)
        self.history_panel = HistoryPanel(self.history)
        self.tabs.addTab(self.queue_panel, "Download Queue")
        self.tabs.addTab(self.history_panel, "History")
        right_layout.addWidget(self.tabs, 1)
        splitter.addWidget(right)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([440, 760])
        self.main_splitter = splitter
        root.addWidget(splitter, 1)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage(f"Output: {self.settings.output_dir}")

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.app_icon, self)
        self.tray.setToolTip("YouTube Audio Batch Downloader")
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def _update_ffmpeg_badge(self) -> None:
        if self.ffmpeg_path:
            self.ffmpeg_badge.setObjectName("badgeOk")
            self.ffmpeg_badge.setText("● FFmpeg พร้อมใช้งาน")
        else:
            self.ffmpeg_badge.setObjectName("badgeBad")
            self.ffmpeg_badge.setText("● ไม่พบ FFmpeg")
        self.ffmpeg_badge.style().unpolish(self.ffmpeg_badge)
        self.ffmpeg_badge.style().polish(self.ffmpeg_badge)

    # ------------------------------------------------------------------
    # notifications / actions
    def _notify(self, message: str, level: str = "info") -> None:
        self.notice_label.setText(message)
        self.notice_label.setObjectName(
            f"notice{level.capitalize()}" if level in {"info", "warning", "error"} else "noticeInfo"
        )
        self.notice_label.style().unpolish(self.notice_label)
        self.notice_label.style().polish(self.notice_label)
        self.status.showMessage(message)

    @Slot()
    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec():
            dialog.apply_settings()
            self.ffmpeg_path = find_ffmpeg(self.settings.ffmpeg_path)
            self._update_ffmpeg_badge()
            self.status.showMessage(f"Output: {self.settings.output_dir}")
            self._notify("บันทึกการตั้งค่าแล้ว", "info")
            self._update_actions()

    @Slot()
    def open_output_folder(self) -> None:
        path = Path(self.settings.output_dir)
        path.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _update_actions(self) -> None:
        worker_running = self._worker is not None and self._worker.isRunning()
        count = self.queue.count()
        ffmpeg_ok = bool(self.ffmpeg_path)
        # Starting a second batch while one is still winding down is unsafe.
        self.single_button.setEnabled(count == 1 and not worker_running and ffmpeg_ok)
        self.all_button.setEnabled(count >= 1 and not worker_running and ffmpeg_ok)
        # Once the user cancels, links must be editable/deletable immediately,
        # even if the worker thread needs a moment to unwind.
        self.url_panel.set_locked(worker_running and not self._cancelling)
        self.queue_panel.pause_button.setEnabled(worker_running)
        self.queue_panel.cancel_all_button.setEnabled(worker_running)

    # ------------------------------------------------------------------
    # download control
    def start_download(self, single: bool) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._notify("กำลังยกเลิกงานก่อนหน้า กรุณารอสักครู่แล้วลองใหม่", "warning")
            return
        self._cancelling = False
        items = self.queue.items()
        if single:
            if len(items) != 1:
                self._notify(
                    "Download Single ใช้ได้เมื่อมี URL เพียง 1 รายการเท่านั้น", "warning"
                )
                return
        else:
            if not items:
                self._notify("ไม่มี URL ในคิว", "warning")
                return
            items = self.queue.eligible_items()
            if not items:
                self._notify("ไม่มีรายการที่ดาวน์โหลดได้ในคิว", "warning")
                return

        for item in items:
            self.queue.update(
                item.id,
                status=ItemStatus.WAITING,
                progress=0.0,
                error="",
                error_detail="",
                output_path="",
                size=None,
                finished_at=None,
            )

        self._batch_ids = [item.id for item in items]
        self._terminal_seen = set()
        self.queue_panel.set_overall(0, len(items), "เตรียมดาวน์โหลด")
        self.queue_panel.set_paused(False)

        worker = DownloadWorker(items, self.settings, self.ffmpeg_path)
        worker.sig_item_started.connect(self._on_item_started)
        worker.sig_item_status.connect(self._on_item_status)
        worker.sig_item_progress.connect(self._on_item_progress)
        worker.sig_item_finished.connect(self._on_item_finished)
        worker.sig_item_failed.connect(self._on_item_failed)
        worker.sig_item_cancelled.connect(self._on_item_cancelled)
        worker.sig_batch_done.connect(self._on_batch_done)
        worker.sig_pause_state.connect(self._on_pause_state)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()
        self._notify(f"เริ่มดาวน์โหลด {len(items)} รายการ (ทีละรายการ)", "info")
        self._update_actions()

    @Slot(str)
    def cancel_item(self, item_id: str) -> None:
        if self._worker and self._worker.isRunning():
            self._cancelling = True
            self._worker.cancel_item(item_id)
            # Release the input panel right away so the user can remove or
            # clear this link without waiting for the thread to unwind.
            self._update_actions()
            self._notify("ยกเลิกรายการแล้ว · สามารถลบหรือล้างลิงก์ได้ทันที", "warning")
        else:
            item = self.queue.get(item_id)
            if item:
                self.queue.update(item.id, status=ItemStatus.CANCELLED)
            self._cancelling = False
            self._update_actions()
            self._notify("ยกเลิกรายการแล้ว", "warning")

    @Slot()
    def cancel_all(self) -> None:
        if self._worker and self._worker.isRunning():
            self._cancelling = True
            self._worker.cancel_all()
            self._update_actions()
            self._notify("กำลังยกเลิกทุกรายการ · สามารถลบหรือล้างลิงก์ได้ทันที", "warning")
        else:
            for item in self.queue.items():
                if not item.is_terminal:
                    self.queue.update(item.id, status=ItemStatus.CANCELLED)
            self._cancelling = False
            self._update_actions()
            self._notify("ยกเลิกทุกรายการแล้ว", "warning")

    @Slot(bool)
    def set_paused(self, paused: bool) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.set_paused(paused)
        else:
            self.queue_panel.set_paused(False)

    # ------------------------------------------------------------------
    # worker signal handlers (executed in GUI thread)
    @Slot(str)
    def _on_item_started(self, item_id: str) -> None:
        self._notify("กำลังเริ่มรายการใหม่...", "info")

    @Slot(str, str)
    def _on_item_status(self, item_id: str, value: str) -> None:
        try:
            status = ItemStatus(value)
        except ValueError:
            status = ItemStatus.DOWNLOADING
        self.queue.update(item_id, status=status)
        self._update_overall(status)

    @Slot(str, float, float, int, int)
    def _on_item_progress(
        self, item_id: str, percent: float, speed: float, received: int, total: int
    ) -> None:
        self.queue.update(
            item_id, progress=percent, speed=speed, bytes_received=received, bytes_total=total
        )

    @Slot(str, str, int, str, float, str)
    def _on_item_finished(
        self, item_id: str, path: str, size: int, title: str, duration: float, thumbnail: str
    ) -> None:
        current = self.queue.get(item_id)
        self.queue.update(
            item_id,
            status=ItemStatus.COMPLETED,
            progress=100.0,
            output_path=path,
            size=size,
            title=title or (current.url if current else ""),
            duration=duration or None,
            thumbnail_url=thumbnail,
            finished_at=time.time(),
            speed=0.0,
        )
        item = self.queue.get(item_id)
        if item:
            self.history.add(item)
        # Successfully downloaded links are one-time tasks: clear the input row
        # and its queue card, but keep the history entry written above.
        if not self.url_panel.remove_row_by_item_id(item_id):
            self.queue.remove(item_id)
        self._update_overall(ItemStatus.COMPLETED)

    @Slot(str, str, str, bool)
    def _on_item_failed(self, item_id: str, message: str, detail: str, rights: bool) -> None:
        self.queue.update(
            item_id,
            status=ItemStatus.FAILED,
            error=message,
            error_detail=detail,
            is_rights_error=rights,
            finished_at=time.time(),
        )
        item = self.queue.get(item_id)
        if item:
            self.history.add(item)
        logger.error("Item failed: %s | %s", message, detail)
        self._notify(message, "error")
        self._update_overall(ItemStatus.FAILED)

    @Slot(str)
    def _on_item_cancelled(self, item_id: str) -> None:
        self.queue.update(item_id, status=ItemStatus.CANCELLED, finished_at=time.time())
        item = self.queue.get(item_id)
        if item:
            self.history.add(item)
        self._update_overall(ItemStatus.CANCELLED)

    @Slot(int, int, int)
    def _on_batch_done(self, success: int, failed: int, total: int) -> None:
        for item_id in self._batch_ids:
            item = self.queue.get(item_id)
            if item and not item.is_terminal:
                self.queue.update(item.id, status=ItemStatus.CANCELLED)
        self.queue_panel.set_overall(total, total, f"เสร็จสิ้น · สำเร็จ {success} ล้มเหลว {failed}")
        self.history_panel.refresh()
        if success and self.settings.notifications:
            self.tray.showMessage(
                "ดาวน์โหลดเสร็จสมบูรณ์",
                f"ดาวน์โหลด MP3 สำเร็จ {success} จาก {total} รายการ",
                QSystemTrayIcon.Information,
                5000,
            )
        self._notify(
            f"ดาวน์โหลดเสร็จ · สำเร็จ {success} / ล้มเหลว {failed} / ทั้งหมด {total}",
            "info" if success else "warning",
        )

    @Slot()
    def _on_worker_finished(self) -> None:
        finished_worker = self.sender()
        if finished_worker is not None and finished_worker is not self._worker:
            return  # ignore a stale worker that has already been replaced
        self.queue_panel.set_busy(False)
        self.queue_panel.set_paused(False)
        self._worker = None
        self._cancelling = False
        self._update_actions()

    @Slot(bool, str)
    def _on_pause_state(self, paused: bool, message: str) -> None:
        self.queue_panel.set_paused(paused)
        self._notify(message, "info")

    # ------------------------------------------------------------------
    # queue observation
    def _on_queue_event(self, event: str, payload) -> None:  # noqa: ANN001
        if event == "items_changed":
            self.queue_panel.rebuild(payload)
            if not (self._worker and self._worker.isRunning()):
                self.queue_panel.set_overall(0, 0)
            self._update_actions()
        elif event == "item_updated":
            self.queue_panel.update_item(payload)
            if payload.is_terminal:
                self._update_overall(payload.status)

    def _update_overall(self, status: ItemStatus | None = None) -> None:
        if not self._batch_ids:
            return
        done = 0
        current = 0
        for index, item_id in enumerate(self._batch_ids):
            item = self.queue.get(item_id)
            if item is None or item.is_terminal:
                # Missing items were already removed after a successful finish.
                done += 1
            elif current == 0:
                current = index + 1
        message = f"กำลังดาวน์โหลดเพลงที่ {current} จาก {len(self._batch_ids)}" if current else "เสร็จสิ้น"
        self.queue_panel.set_overall(done, len(self._batch_ids), message)
        _ = status

    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:  # noqa: ANN001 - Qt event
        if self._worker and self._worker.isRunning():
            answer = QMessageBox.question(
                self,
                "ยืนยันการปิด",
                "กำลังดาวน์โหลดอยู่ ต้องการยกเลิกและปิดโปรแกรมหรือไม่?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                event.ignore()
                return
            self._worker.cancel_all()
            self._worker.wait(3000)
        self.tray.hide()
        event.accept()
