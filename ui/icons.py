"""Application icon: loads the real .ico asset with a drawn fallback."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QLinearGradient, QPainter, QPen, QPixmap


def icon_path() -> Path:
    """Resolve the icon file from source or a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "assets" / "app_icon.ico"


def make_app_icon(size: int = 128) -> QPixmap:
    """Return the app icon at *size*, sourced from assets/app_icon.ico."""
    source = icon_path()
    if source.is_file():
        image = QImage(str(source))
        if not image.isNull():
            canvas = QPixmap(size, size)
            canvas.fill(Qt.transparent)
            scaled = QPixmap.fromImage(image).scaled(
                size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            painter = QPainter(canvas)
            painter.drawPixmap(
                (size - scaled.width()) // 2,
                (size - scaled.height()) // 2,
                scaled,
            )
            painter.end()
            return canvas
    return _draw_fallback(size)


def _draw_fallback(size: int) -> QPixmap:
    """Original generated icon, used only when the asset is missing."""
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
