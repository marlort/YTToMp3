"""URL input panel with per-row validation and automatic queue sync."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    CardWidget,
    CaptionLabel,
    FluentIcon,
    LineEdit,
    PrimaryPushButton,
    PushButton,
    SmoothScrollArea,
    SubtitleLabel,
    TransparentToolButton,
)

from core.queue_manager import QueueManager
from ui.theme import MUTED, MUTED_LIGHT
from utils.validators import validate_url

MAX_URL_ROWS = 50


@dataclass
class _Row:
    frame: QFrame
    edit: LineEdit
    remove: TransparentToolButton
    number: CaptionLabel
    timer: QTimer
    item_id: str | None = None


class UrlInputPanel(CardWidget):
    notice = Signal(str, str)
    urlsChanged = Signal(list)

    def __init__(self, queue: QueueManager, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("urlPanel")
        self.setBorderRadius(12)
        self.queue = queue
        self._rows: list[_Row] = []
        self._locked = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        title = SubtitleLabel("YouTube URL")
        header.addWidget(title)
        header.addStretch()
        self.count_label = CaptionLabel("0 / 50")
        self.count_label.setTextColor(MUTED_LIGHT, MUTED)
        header.addWidget(self.count_label)
        layout.addLayout(header)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.add_button = PrimaryPushButton(FluentIcon.ADD, "Add URL")
        self.add_button.clicked.connect(self.add_row)
        self.paste_button = PushButton(FluentIcon.PASTE, "Paste")
        self.paste_button.clicked.connect(self.paste_from_clipboard)
        self.clear_button = PushButton(FluentIcon.DELETE, "Clear All")
        self.clear_button.clicked.connect(self.clear_all)
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.paste_button)
        buttons.addWidget(self.clear_button)
        buttons.addStretch()
        layout.addLayout(buttons)

        self.scroll = SmoothScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setMinimumHeight(126)
        self.scroll.setMaximumHeight(230)
        self.container = QWidget()
        self.rows_layout = QVBoxLayout(self.container)
        self.rows_layout.setContentsMargins(2, 2, 2, 2)
        self.rows_layout.setSpacing(6)
        self.rows_layout.addStretch()
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

        hint = CaptionLabel(
            "วางลิงก์แล้วระบบจะตรวจสอบและเพิ่มลงคิวอัตโนมัติ (รองรับสูงสุด 50 รายการ)"
        )
        hint.setTextColor(MUTED_LIGHT, MUTED)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.add_row(focus=False)

    # ------------------------------------------------------------------
    # public API
    def urls(self) -> list[str]:
        return [row.edit.text().strip() for row in self._rows if row.edit.text().strip()]

    @property
    def row_count(self) -> int:
        return len(self._rows)

    def set_locked(self, locked: bool) -> None:
        self._locked = locked
        for widget in (self.add_button, self.paste_button, self.clear_button):
            widget.setEnabled(not locked)
        for row in self._rows:
            row.edit.setReadOnly(locked)
            row.remove.setEnabled(not locked)

    def add_row(self, url: str = "", focus: bool = True) -> _Row | None:
        if len(self._rows) >= MAX_URL_ROWS:
            self.notice.emit("เพิ่มได้สูงสุด 50 URL ต่อครั้ง", "warning")
            return None
        index = len(self._rows) + 1
        frame = QFrame()
        frame.setObjectName("urlRow")
        row_layout = QHBoxLayout(frame)
        row_layout.setContentsMargins(8, 4, 8, 4)
        row_layout.setSpacing(8)

        number = CaptionLabel(f"{index:02d}")
        number.setTextColor(MUTED_LIGHT, MUTED)
        number.setFixedWidth(26)
        edit = LineEdit()
        edit.setPlaceholderText("https://www.youtube.com/watch?v=...")
        edit.setClearButtonEnabled(True)
        remove = TransparentToolButton(FluentIcon.CLOSE)
        remove.setFixedSize(30, 30)
        remove.setToolTip("ลบช่องนี้")
        row_layout.addWidget(number)
        row_layout.addWidget(edit, 1)
        row_layout.addWidget(remove)

        row = _Row(frame, edit, remove, number, QTimer(self))
        row.timer.setSingleShot(True)
        row.timer.setInterval(320)
        row.timer.timeout.connect(lambda r=row: self._validate_row(r))
        self._rows.append(row)
        self.rows_layout.insertWidget(self.rows_layout.count() - 1, frame)

        edit.textChanged.connect(lambda _text, r=row: self._schedule_validation(r))
        remove.clicked.connect(lambda _checked=False, r=row: self.remove_row(r))
        if url:
            edit.setText(url)
        if focus:
            edit.setFocus()
        self._update_count()
        return row

    def remove_row_by_item_id(self, item_id: str) -> bool:
        """Remove the URL row linked to a completed queue item, if present."""
        for row in list(self._rows):
            if row.item_id == item_id:
                self.remove_row(row)
                return True
        return False

    def remove_row(self, row: _Row) -> None:
        if row not in self._rows:
            return
        if row.item_id:
            self.queue.remove(row.item_id)
            row.item_id = None
        if len(self._rows) == 1:
            row.edit.clear()
            self._clear_error(row)
        else:
            self._rows.remove(row)
            row.timer.stop()
            self.rows_layout.removeWidget(row.frame)
            row.frame.setParent(None)
            row.frame.deleteLater()
            self._renumber()
        self._update_count()
        self.urlsChanged.emit(self.urls())

    def clear_all(self) -> None:
        if self._locked:
            return
        self.queue.clear()
        for row in list(self._rows):
            row.timer.stop()
            row.item_id = None
            self.rows_layout.removeWidget(row.frame)
            row.frame.setParent(None)
            row.frame.deleteLater()
        self._rows.clear()
        self.add_row(focus=False)
        self._update_count()
        self.urlsChanged.emit([])
        self.notice.emit("ล้าง URL ทั้งหมดแล้ว", "info")

    def paste_from_clipboard(self) -> None:
        if self._locked:
            return
        clipboard = QApplication.clipboard()
        text = clipboard.text().strip() if clipboard else ""
        if not text:
            self.notice.emit("Clipboard ไม่มีข้อมูล URL", "warning")
            return
        values = [part.strip() for part in text.replace(",", "\n").splitlines() if part.strip()]
        added = 0
        for value in values:
            empty = next((r for r in self._rows if not r.edit.text().strip()), None)
            target = empty or self.add_row(focus=False)
            if target is None:
                break
            target.edit.setText(value)
            added += 1
        self.notice.emit(f"วาง URL {added} รายการจาก Clipboard แล้ว", "info")

    # ------------------------------------------------------------------
    # validation
    def _schedule_validation(self, row: _Row) -> None:
        row.timer.stop()
        row.timer.start()

    def _validate_row(self, row: _Row) -> None:
        if row not in self._rows:
            return
        raw = row.edit.text().strip()
        if not raw:
            if row.item_id:
                self.queue.remove(row.item_id)
                row.item_id = None
            self._clear_error(row)
            self._notify_urls()
            return

        validation = validate_url(raw)
        if not validation.valid:
            self._drop_item(row)
            self._set_error(row, True)
            self.notice.emit(f"URL ไม่ถูกต้อง: {validation.reason}", "warning")
            self._notify_urls()
            return

        existing = self.queue.find_by_url(validation.url)
        if existing is not None and existing.id != row.item_id:
            self._drop_item(row)
            self._set_error(row, True)
            self.notice.emit("URL นี้ซ้ำกับรายการที่มีอยู่แล้ว", "warning")
            self._notify_urls()
            return

        self._set_error(row, False)
        if row.item_id:
            current = self.queue.get(row.item_id)
            if current is not None and current.url == validation.url:
                self._notify_urls()
                return
            updated = self.queue.replace_url(row.item_id, validation.url)
            if updated is not None:
                self.notice.emit("อัปเดต URL ในคิวแล้ว", "info")
            else:
                self._drop_item(row)
                self._set_error(row, True)
                self.notice.emit("ไม่สามารถอัปเดต URL นี้ได้", "warning")
        else:
            item = self.queue.add_validated(validation)
            if item is None:
                self._set_error(row, True)
                self.notice.emit("ไม่สามารถเพิ่ม URL ลงคิวได้", "warning")
            else:
                row.item_id = item.id
                self.notice.emit("เพิ่ม URL ลงคิวแล้ว", "info")
        self._notify_urls()

    def _drop_item(self, row: _Row) -> None:
        if row.item_id:
            self.queue.remove(row.item_id)
            row.item_id = None

    def _notify_urls(self) -> None:
        self.urlsChanged.emit(self.urls())

    @staticmethod
    def _set_error(row: _Row, invalid: bool) -> None:
        row.frame.setProperty("invalid", "true" if invalid else "false")
        row.edit.setError(invalid)
        row.frame.style().unpolish(row.frame)
        row.frame.style().polish(row.frame)

    @staticmethod
    def _clear_error(row: _Row) -> None:
        UrlInputPanel._set_error(row, False)

    def _renumber(self) -> None:
        for index, row in enumerate(self._rows, start=1):
            row.number.setText(f"{index:02d}")

    def _update_count(self) -> None:
        self.count_label.setText(f"{len(self._rows)} / {MAX_URL_ROWS}")
