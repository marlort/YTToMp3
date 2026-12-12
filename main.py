"""Entry point for YouTube Audio Downloader."""
from __future__ import annotations

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from config.settings import Settings
from ui.main_window import MainWindow
from ui.theme import apply_theme
from utils.logger import setup_logger


def main() -> int:
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    logger = setup_logger()
    logger.info("Application starting")
    app = QApplication(sys.argv)
    app.setApplicationName("YouTube Audio Downloader")
    app.setOrganizationName("LocalTools")

    try:
        settings = Settings.load()
        apply_theme(app, settings.theme)
        window = MainWindow(settings)
        window.show()
    except Exception as exc:  # noqa: BLE001 - startup boundary
        logger.exception("Failed to start application")
        QMessageBox.critical(None, "Startup error", f"ไม่สามารถเริ่มโปรแกรมได้:\n{exc}")
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
