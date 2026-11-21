"""Programmatically drawn application icons (no external assets required)."""
from __future__ import annotations

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen, QPixmap


def make_app_icon(size: int = 128) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    gradient = QLinearGradient(0, 0, size, size)
    gradient.setColorAt(0.0, QColor("#7c6cff"))
    gradient.setColorAt(1.0, QColor("#00d2a8"))
    painter.setBrush(QBrush(gradient))
    painter.setPen(Qt.NoPen)
    radius = int(size * 0.22)
    painter.drawRoundedRect(0, 0, size, size, radius, radius)

    # simple music note
    painter.setPen(QPen(QColor("white"), max(3, int(size * 0.045)), Qt.SolidLine, Qt.RoundCap))
    painter.setBrush(QBrush(QColor("white")))
    stem_x = size * 0.62
    painter.drawLine(QPointF(stem_x, size * 0.28), QPointF(stem_x, size * 0.68))
    painter.drawLine(QPointF(stem_x, size * 0.28), QPointF(size * 0.82, size * 0.21))
    painter.drawEllipse(QPointF(size * 0.43, size * 0.70), size * 0.14, size * 0.10)
    painter.drawEllipse(QPointF(size * 0.72, size * 0.62), size * 0.12, size * 0.09)
    painter.drawLine(QPointF(size * 0.57, size * 0.67), QPointF(size * 0.60, size * 0.29))
    painter.end()
    return pixmap
