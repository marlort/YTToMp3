"""Entry point for YouTube Audio Batch Downloader."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from config.settings import Settings
from ui.main_window import MainWindow
from utils.logger import setup_logger


def resource_path(relative: str) -> Path:
    """Resolve resources both from source and from a PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


def load_stylesheet(app: QApplication) -> None:
    qss = resource_path("styles/dark_theme.qss")
    if qss.exists():
        app.setStyleSheet(qss.read_text(encoding="utf-8"))


def main() -> int:
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    logger = setup_logger()
    logger.info("Application starting")
    app = QApplication(sys.argv)
    app.setApplicationName("YouTube Audio Batch Downloader")
    app.setOrganizationName("LocalTools")
    load_stylesheet(app)

    try:
        settings = Settings.load()
        window = MainWindow(settings)
        window.show()
    except Exception as exc:  # noqa: BLE001 - startup boundary
        logger.exception("Failed to start application")
        QMessageBox.critical(None, "Startup error", f"ไม่สามารถเริ่มโปรแกรมได้:\n{exc}")
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
