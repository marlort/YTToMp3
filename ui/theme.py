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
SUCCESS_LIGHT = "#1a7f37"
DANGER = "#ff99a4"
DANGER_LIGHT = "#c42b1c"
WARNING = "#f0c674"
WARNING_LIGHT = "#9a6700"
MUTED = "#9d9d9d"
MUTED_LIGHT = "#5f6368"

VALID_THEMES = ("dark", "light")

_DARK_STATUS = {
    "Waiting": MUTED,
    "Fetching Information": "#75b8ff",
    "Downloading": "#75b8ff",
    "Converting": "#c9a6ff",
    "Completed": SUCCESS,
    "Failed": DANGER,
    "Cancelled": WARNING,
}

_LIGHT_STATUS = {
    "Waiting": MUTED_LIGHT,
    "Fetching Information": "#0969da",
    "Downloading": "#0969da",
    "Converting": "#8250df",
    "Completed": SUCCESS_LIGHT,
    "Failed": DANGER_LIGHT,
    "Cancelled": WARNING_LIGHT,
}

_mode = "dark"


def normalize_theme(value: str | None) -> str:
    """Return a supported theme name for *value* (falls back to dark)."""
    return "light" if str(value or "").strip().lower() == "light" else "dark"


def current_theme() -> str:
    """Return the theme currently applied to the application."""
    return _mode


def shell_stylesheet_path(mode: str | None = None) -> Path:
    """Resolve the shell .qss file for *mode* from source or a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    name = "light_theme.qss" if normalize_theme(mode or _mode) == "light" else "dark_theme.qss"
    return base / "styles" / name


def apply_theme(app: QApplication | None = None, mode: str | None = None) -> str:
    """Apply the dark or light Fluent theme. Returns the applied theme name."""
    global _mode
    _mode = normalize_theme(mode or _mode)
    app = app or QApplication.instance()

    setTheme(Theme.LIGHT if _mode == "light" else Theme.DARK)
    setThemeColor(ACCENT)

    if app is not None:
        app.setFont(QFont("Segoe UI", 10))
        qss = shell_stylesheet_path(_mode)
        app.setStyleSheet(qss.read_text(encoding="utf-8") if qss.exists() else "")
    return _mode


def status_color(status: str) -> str:
    """Return the foreground colour used for a download status."""
    palette = _LIGHT_STATUS if _mode == "light" else _DARK_STATUS
    return palette.get(status, MUTED_LIGHT if _mode == "light" else MUTED)
