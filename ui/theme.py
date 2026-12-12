"""Fluent design theme setup shared by the app and the tests."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, setTheme, setThemeColor

# Accent colours used across the interface.
ACCENT = "#4cc2ff"
SUCCESS = "#6ccb5f"
DANGER = "#ff99a4"
WARNING = "#f0c674"
MUTED = "#9d9d9d"

_STATUS_COLORS = {
    "Waiting": MUTED,
    "Fetching Information": "#75b8ff",
    "Downloading": "#75b8ff",
    "Converting": "#c9a6ff",
    "Completed": SUCCESS,
    "Failed": DANGER,
    "Cancelled": WARNING,
}


def shell_stylesheet_path() -> Path:
    """Resolve styles/dark_theme.qss from source or a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "styles" / "dark_theme.qss"


def apply_theme(app: QApplication | None = None) -> None:
    """Switch the whole widget set to the dark Fluent theme."""
    app = app or QApplication.instance()
    if app is not None:
        app.setFont(QFont("Segoe UI", 10))
        qss = shell_stylesheet_path()
        if qss.exists():
            app.setStyleSheet(qss.read_text(encoding="utf-8"))
    setTheme(Theme.DARK)
    setThemeColor(ACCENT)


def status_color(status: str) -> str:
    """Return the foreground colour used for a download status."""
    return _STATUS_COLORS.get(status, MUTED)
