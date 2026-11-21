"""Download history tab."""
from __future__ import annotations

import datetime

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.history import HistoryStore
from core.models import ItemStatus


class HistoryPanel(QWidget):
    def __init__(self, store: HistoryStore, parent=None) -> None:
        super().__init__(parent)
        self.store = store
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("Download History")
        title.setObjectName("sectionTitle")
        header.addWidget(title)
        header.addStretch()
        clear = QPushButton("Clear History")
        clear.setObjectName("danger")
        clear.clicked.connect(self.clear)
        header.addWidget(clear)
        layout.addLayout(header)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["เวลา", "ชื่อไฟล์", "URL", "สถานะ", "ขนาด"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 145)
        self.table.setColumnWidth(3, 130)
        self.table.setColumnWidth(4, 90)
        self.table.doubleClicked.connect(self._open_selected)
        layout.addWidget(self.table)
        self.refresh()

    def refresh(self) -> None:
        entries = self.store.load()
        self.table.setRowCount(0)
        for entry in entries:
            row = self.table.rowCount()
            self.table.insertRow(row)
            timestamp = entry.get("finished_at", 0)
            try:
                date = datetime.datetime.fromtimestamp(float(timestamp)).strftime("%Y-%m-%d %H:%M")
            except (TypeError, ValueError, OSError):
                date = "-"
            status = entry.get("status", "")
            display_status = ItemStatus(status).label if status in ItemStatus._value2member_map_ else status
            values = [
                date,
                str(entry.get("title", "")),
                str(entry.get("url", "")),
                display_status,
                str(entry.get("size") or ""),
            ]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                cell.setToolTip(value)
                if col == 3:
                    color = {
                        "Completed": "#4ade80",
                        "Failed": "#ff6b6b",
                        "Cancelled": "#ffc371",
                    }.get(status, "#9aa3bb")
                    cell.setForeground(QColor(color))
                self.table.setItem(row, col, cell)

    def clear(self) -> None:
        self.store.clear()
        self.refresh()

    def _open_selected(self, index) -> None:  # noqa: ANN001 - Qt index
        row = index.row()
        entries = self.store.load()
        if 0 <= row < len(entries):
            path = entries[row].get("output_path", "")
            if path:
                QDesktopServices.openUrl(QUrl.fromLocalFile(path))
