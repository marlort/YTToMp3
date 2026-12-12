"""Download queue view with per-item cards and overall progress."""
from __future__ import annotations

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    CaptionLabel,
    FluentIcon,
    ProgressBar,
    PushButton,
    SimpleCardWidget,
    SmoothScrollArea,
    StrongBodyLabel,
    SubtitleLabel,
    TransparentPushButton,
)

from core.models import DownloadItem, ItemStatus
from ui.theme import MUTED, MUTED_LIGHT, SUCCESS, SUCCESS_LIGHT, status_color


def format_size(num: float | None) -> str:
    if not num or num <= 0:
        return "—"
    units = ["B", "KB", "MB", "GB"]
    value = float(num)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return "—"


def format_speed(speed: float) -> str:
    if not speed or speed <= 0:
        return ""
    return f"{format_size(speed)}/s"


def format_duration(seconds: float | None) -> str:
    if not seconds or seconds <= 0:
        return "—"
    seconds = int(seconds)
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


class _ShrinkLabel:
    """Allow a label to shrink below its text width so cards never overflow."""

    def minimumSizeHint(self):  # noqa: N802 - Qt naming
        hint = super().minimumSizeHint()
        hint.setWidth(0)
        return hint


class _ElidedLabel(_ShrinkLabel, StrongBodyLabel):
    """Single-line label that elides its text to the available width."""

    def setText(self, text: str) -> None:  # noqa: N802 - Qt naming
        self._full_text = text
        super().setText(text)
        self.setToolTip(text)
        self._apply_elide()

    def resizeEvent(self, event):  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        self._apply_elide()

    def _apply_elide(self) -> None:
        text = getattr(self, "_full_text", "")
        width = self.contentsRect().width()
        if width <= 0:
            return
        elided = self.fontMetrics().elidedText(text, Qt.ElideRight, width)
        QLabel.setText(self, elided)


class QueueItemWidget(SimpleCardWidget):
    cancelRequested = Signal(str)

    def __init__(self, item: DownloadItem, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("queueCard")
        self.setBorderRadius(8)
        self.item_id = item.id
        self.item = item
        self._network = QNetworkAccessManager(self)
        self._thumbnail_loaded = False

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        # The thumbnail box only becomes visible once a real image arrives, so
        # a card without fetched metadata stays compact and shows the URL only.
        self.thumb = QLabel()
        self.thumb.setFixedSize(64, 48)
        self.thumb.setAlignment(Qt.AlignCenter)
        self.thumb.setStyleSheet("background: transparent; border-radius: 6px;")
        self.thumb.setVisible(False)
        layout.addWidget(self.thumb, 0, Qt.AlignVCenter)

        middle = QVBoxLayout()
        middle.setSpacing(4)
        self.title_label = _ElidedLabel(item.title or item.url)
        self.progress = ProgressBar()
        self.progress.setFixedHeight(5)
        self.progress.setMaximum(100)
        self.meta_label = CaptionLabel("")
        self.meta_label.setTextColor(MUTED_LIGHT, MUTED)
        middle.addWidget(self.title_label)
        middle.addWidget(self.progress)
        middle.addWidget(self.meta_label)
        layout.addLayout(middle, 1)

        right = QHBoxLayout()
        right.setSpacing(8)
        self.status_label = CaptionLabel(ItemStatus.WAITING.value)
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.size_label = CaptionLabel("—")
        self.size_label.setTextColor(MUTED_LIGHT, MUTED)
        self.size_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.cancel_button = TransparentPushButton(FluentIcon.CANCEL, "ยกเลิก")
        self.cancel_button.setFixedHeight(28)
        self.cancel_button.clicked.connect(lambda: self.cancelRequested.emit(self.item_id))
        right.addWidget(self.status_label, 0, Qt.AlignVCenter)
        right.addWidget(self.size_label, 0, Qt.AlignVCenter)
        right.addWidget(self.cancel_button, 0, Qt.AlignVCenter)
        layout.addLayout(right)

        self.update_item(item)

    def update_item(self, item: DownloadItem) -> None:
        if item.id != self.item_id:
            return
        title = item.title.strip()
        # One line only: the real video title when known, otherwise the URL.
        self.title_label.setText(title or item.url)
        status = item.status
        percent = int(max(0.0, min(100.0, item.progress)))
        color = status_color(status.value)
        self.status_label.setText(f"{status.value} · {percent}%")
        self.status_label.setTextColor(color, color)

        self.progress.setValue(percent)
        speed = format_speed(item.speed)
        parts = [f"ระยะเวลา {format_duration(item.duration)}"]
        if speed:
            parts.append(speed)
        if item.bytes_total:
            parts.append(f"{format_size(item.bytes_received)} / {format_size(item.bytes_total)}")
        if item.error:
            parts.append(item.error)
        self.meta_label.setText(" · ".join(parts))
        self.meta_label.setToolTip(item.error_detail or "")
        self.size_label.setText(
            format_size(item.size) if item.status == ItemStatus.COMPLETED else "—"
        )

        active = item.status in {
            ItemStatus.FETCHING,
            ItemStatus.DOWNLOADING,
            ItemStatus.CONVERTING,
        }
        self.progress.setVisible(active)
        self.meta_label.setVisible(active or bool(item.error))

        if item.status in {ItemStatus.COMPLETED, ItemStatus.FAILED, ItemStatus.CANCELLED}:
            self.cancel_button.setEnabled(False)
        self.item = item
        if item.thumbnail_url and not self._thumbnail_loaded:
            self._load_thumbnail(item.thumbnail_url)

    def _load_thumbnail(self, url: str) -> None:
        self._thumbnail_loaded = True
        try:
            reply = self._network.get(QNetworkRequest(QUrl(url)))
            reply.finished.connect(lambda r=reply: self._on_thumbnail(r))
        except Exception:  # noqa: BLE001 - thumbnail is optional
            pass

    def _on_thumbnail(self, reply) -> None:  # noqa: ANN001 - Qt reply type
        try:
            data = bytes(reply.readAll())
            pixmap = QPixmap()
            if pixmap.loadFromData(data):
                scaled = pixmap.scaled(
                    self.thumb.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.thumb.setPixmap(scaled)
                self.thumb.setVisible(True)
        except Exception:  # noqa: BLE001
            pass
        finally:
            reply.deleteLater()


class DownloadQueuePanel(QWidget):
    cancelItemRequested = Signal(str)
    cancelAllRequested = Signal()
    pauseToggled = Signal(bool)
    openOutputRequested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._cards: dict[str, QueueItemWidget] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(8)
        title = SubtitleLabel("Download Queue")
        header.addWidget(title)
        header.addStretch()
        self.pause_button = PushButton(FluentIcon.PAUSE, "Pause")
        self.pause_button.setToolTip("หยุดหลังรายการปัจจุบัน (ปลอดภัยต่อไฟล์)")
        self.pause_button.clicked.connect(self._toggle_pause)
        self.cancel_all_button = PushButton(FluentIcon.CANCEL, "Cancel All")
        self.cancel_all_button.clicked.connect(self.cancelAllRequested.emit)
        self.open_folder_button = PushButton(FluentIcon.FOLDER, "Open Folder")
        self.open_folder_button.clicked.connect(self.openOutputRequested.emit)
        header.addWidget(self.pause_button)
        header.addWidget(self.cancel_all_button)
        header.addWidget(self.open_folder_button)
        layout.addLayout(header)

        overall_row = QHBoxLayout()
        overall_row.setSpacing(10)
        self.overall_label = CaptionLabel("ความคืบหน้ารวม · 0 / 0")
        self.overall_label.setTextColor(MUTED, MUTED)
        self.overall_bar = ProgressBar()
        self.overall_bar.setFixedHeight(6)
        self.overall_bar.setMaximum(100)
        self.overall_bar.setCustomBarColor(SUCCESS_LIGHT, SUCCESS)
        overall_row.addWidget(self.overall_label)
        overall_row.addWidget(self.overall_bar, 1)
        layout.addLayout(overall_row)

        self.scroll = SmoothScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.cards_layout = QVBoxLayout(self.container)
        self.cards_layout.setContentsMargins(2, 2, 2, 2)
        self.cards_layout.setSpacing(8)
        self.cards_layout.addStretch()
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

        self.empty_label = CaptionLabel(
            "ยังไม่มีรายการในคิว — เพิ่ม URL ด้านบนเพื่อเริ่มดาวน์โหลด"
        )
        self.empty_label.setTextColor(MUTED, MUTED)
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.cards_layout.insertWidget(0, self.empty_label)

        self._paused = False

    # ------------------------------------------------------------------
    def rebuild(self, items: list[DownloadItem]) -> None:
        """Rebuild cards when items are added/removed/reordered."""
        for card in self._cards.values():
            self.cards_layout.removeWidget(card)
            card.setParent(None)
            card.deleteLater()
        self._cards.clear()
        self.empty_label.setVisible(not items)
        for item in items:
            self._add_card(item)

    def update_item(self, item: DownloadItem) -> None:
        card = self._cards.get(item.id)
        if card is not None:
            card.update_item(item)

    def set_overall(self, done: int, total: int, message: str = "") -> None:
        percent = int(done / total * 100) if total else 0
        self.overall_bar.setValue(percent)
        text = f"ความคืบหน้ารวม · {done} / {total}"
        if message:
            text += f" · {message}"
        self.overall_label.setText(text)

    def set_busy(self, busy: bool) -> None:
        for card in self._cards.values():
            card.cancel_button.setEnabled(not card.item.status.is_terminal)

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        self.pause_button.setText("▶ Resume" if paused else "⏸ Pause")

    def _toggle_pause(self) -> None:
        self.pauseToggled.emit(not self._paused)

    def _add_card(self, item: DownloadItem) -> None:
        card = QueueItemWidget(item)
        card.cancelRequested.connect(self.cancelItemRequested.emit)
        self._cards[item.id] = card
        self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)


def open_path(path: str) -> None:
    if path:
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))
