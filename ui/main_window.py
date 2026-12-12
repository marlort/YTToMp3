"""Main application window wiring UI, queue and download worker together."""
from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QSize, QUrl, Qt, Slot
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSplitter,
    QStatusBar,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    CardWidget,
    CaptionLabel,
    FluentIcon,
    MessageBox,
    PrimaryPushButton,
    PushButton,
    SubtitleLabel,
    TabWidget,
    TitleLabel,
    TransparentToolButton,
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
from ui.theme import MUTED, MUTED_LIGHT, apply_theme, current_theme
from ui.url_input import UrlInputPanel
from utils.logger import get_logger
from workers.download_worker import DownloadWorker

logger = get_logger()

_NOTICE_STYLES = {
    "dark": {
        "info": ("#9ccfff", "#19232f", "#2b4a6b"),
        "warning": ("#f2d07a", "#2a2318", "#5b4a24"),
        "error": ("#ffb3b3", "#2c1c1e", "#6b2b2f"),
    },
    "light": {
        "info": ("#0b5cab", "#e8f2fd", "#b6d5f2"),
        "warning": ("#7a5a00", "#fdf6e3", "#e8d69a"),
        "error": ("#8c1d18", "#fdecec", "#f2b8b5"),
    },
}


class MainWindow(QMainWindow):
    def __init__(self, settings: Settings | None = None, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings or Settings.load()
        apply_theme(QApplication.instance(), self.settings.theme)
        self.setWindowTitle("YouTube Audio Downloader")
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
        self._notice: tuple[str, str] = ("", "info")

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
        central.setObjectName("appRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 14, 18, 10)
        root.setSpacing(12)

        # header
        header = CardWidget()
        header.setBorderRadius(12)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 14)
        header_layout.setSpacing(14)
        icon_label = QLabel()
        icon_label.setPixmap(make_app_icon(52))
        icon_label.setFixedSize(52, 52)
        header_layout.addWidget(icon_label)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title = TitleLabel("YouTube Audio Downloader")
        title.setObjectName("appTitle")
        title.setStyleSheet("font-size: 24px; font-weight: 600;")
        subtitle = CaptionLabel(
            "ดาวน์โหลดเสียงเป็น MP3 แบบหลายรายการ · รองรับเฉพาะเนื้อหาที่อนุญาต"
        )
        subtitle.setTextColor(MUTED_LIGHT, MUTED)
        subtitle.setWordWrap(True)
        subtitle.setMaximumWidth(620)
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header_layout.addLayout(titles, 1)
        self.theme_button = TransparentToolButton()
        self.theme_button.setFixedSize(36, 36)
        self.theme_button.setIconSize(QSize(18, 18))
        self.theme_button.clicked.connect(self.toggle_theme)
        self._refresh_theme_button()
        header_layout.addWidget(self.theme_button)
        settings_button = PushButton(FluentIcon.SETTING, "Settings")
        settings_button.clicked.connect(self.open_settings)
        header_layout.addWidget(settings_button)
        root.addWidget(header)

        self.notice_label = QLabel("")
        self.notice_label.setObjectName("noticeBar")
        self.notice_label.setWordWrap(True)
        self.notice_label.setVisible(False)
        root.addWidget(self.notice_label)

        # Two-column workspace: URLs + download controls on the left,
        # queue/history on the right.
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(12)

        left = QWidget()
        left.setMinimumWidth(380)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(10)

        left_title = SubtitleLabel("1 · ใส่ลิงก์และเริ่มดาวน์โหลด")
        left_layout.addWidget(left_title)

        self.url_panel = UrlInputPanel(self.queue)
        self.url_panel.notice.connect(self._notify)
        left_layout.addWidget(self.url_panel)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.single_button = PrimaryPushButton(FluentIcon.PLAY, "Download This")
        self.single_button.setObjectName("primary")
        self.single_button.setMinimumHeight(38)
        self.single_button.setToolTip("ใช้ได้เมื่อมี URL เพียง 1 รายการ")
        self.single_button.clicked.connect(lambda: self.start_download(single=True))
        self.all_button = PushButton(FluentIcon.DOWNLOAD, "Download All")
        self.all_button.setObjectName("success")
        self.all_button.setMinimumHeight(38)
        self.all_button.setToolTip("ดาวน์โหลดทุก URL ตามลำดับคิว")
        self.all_button.clicked.connect(lambda: self.start_download(single=False))
        actions.addWidget(self.single_button, 1)
        actions.addWidget(self.all_button, 1)
        left_layout.addLayout(actions)

        left_layout.addStretch()
        splitter.addWidget(left)

        right = QWidget()
        right.setMinimumWidth(430)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(4, 0, 0, 0)
        right_layout.setSpacing(10)

        right_title = SubtitleLabel("2 · ติดตามสถานะและประวัติ")
        right_layout.addWidget(right_title)

        self.tabs = TabWidget()
        self.queue_panel = DownloadQueuePanel()
        self.queue_panel.cancelItemRequested.connect(self.cancel_item)
        self.queue_panel.cancelAllRequested.connect(self.cancel_all)
        self.queue_panel.pauseToggled.connect(self.set_paused)
        self.queue_panel.openOutputRequested.connect(self.open_output_folder)
        self.history_panel = HistoryPanel(self.history)
        self.tabs.addTab(self.queue_panel, "Download Queue", FluentIcon.DOWNLOAD)
        self.tabs.addTab(self.history_panel, "History", FluentIcon.HISTORY)
        # Tabs are for switching only: no close (X) or add (+) chrome.
        self.tabs.setTabsClosable(False)
        self.tabs.tabBar.setAddButtonVisible(False)
        right_layout.addWidget(self.tabs, 1)
        splitter.addWidget(right)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([460, 760])
        self.main_splitter = splitter
        root.addWidget(splitter, 1)

        self.status = QStatusBar()
        self.status.setSizeGripEnabled(False)
        self.setStatusBar(self.status)
        self.status.showMessage(f"Output: {self.settings.output_dir}")

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.app_icon, self)
        self.tray.setToolTip("YouTube Audio Downloader")
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def _refresh_theme_button(self) -> None:
        light = current_theme() == "light"
        self.theme_button.setIcon(
            FluentIcon.QUIET_HOURS if light else FluentIcon.BRIGHTNESS
        )
        self.theme_button.setToolTip(
            "สลับเป็นโหมดมืด (Dark)" if light else "สลับเป็นโหมดสว่าง (White)"
        )

    @Slot()
    def toggle_theme(self) -> None:
        new_mode = "dark" if current_theme() == "light" else "light"
        self.settings.theme = apply_theme(QApplication.instance(), new_mode)
        self._refresh_theme_button()
        # Re-apply colours that widgets painted explicitly, not through QSS.
        for item in self.queue.items():
            self.queue_panel.update_item(item)
        self.history_panel.refresh()
        if self._notice[0]:
            self._notify(*self._notice)
        try:
            self.settings.save()
        except OSError:
            logger.exception("Could not save the theme setting")

    # ------------------------------------------------------------------
    # notifications / actions
    def _notify(self, message: str, level: str = "info") -> None:
        self._notice = (message, level)
        palette = _NOTICE_STYLES[current_theme()]
        foreground, background, border = palette.get(level, palette["info"])
        self.notice_label.setStyleSheet(
            f"color:{foreground}; background:{background}; border:1px solid {border};"
            "border-radius:6px; padding:8px 12px; font-size:12px;"
        )
        self.notice_label.setText(message)
        self.notice_label.setVisible(bool(message))
        self.status.showMessage(message)

    @Slot()
    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec():
            dialog.apply_settings()
            self.ffmpeg_path = find_ffmpeg(self.settings.ffmpeg_path)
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
        worker.sig_item_meta.connect(self._on_item_meta)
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

    @Slot(str, str, float, str)
    def _on_item_meta(
        self, item_id: str, title: str, duration: float, thumbnail: str
    ) -> None:
        # The queue card switches from the raw URL to the real video title and
        # thumbnail as soon as yt-dlp resolves the metadata.
        self.queue.update(
            item_id,
            title=title or "",
            duration=duration or None,
            thumbnail_url=thumbnail or "",
        )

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
            box = MessageBox(
                "ยืนยันการปิด",
                "กำลังดาวน์โหลดอยู่ ต้องการยกเลิกและปิดโปรแกรมหรือไม่?",
                self,
            )
            box.yesButton.setText("ปิดโปรแกรม")
            box.cancelButton.setText("ยกเลิก")
            if box.exec() != QDialog.Accepted:
                event.ignore()
                return
            self._worker.cancel_all()
            self._worker.wait(3000)
        self.tray.hide()
        event.accept()
