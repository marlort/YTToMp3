"""Functional UI tests for URL input rules and button states."""
from __future__ import annotations

import time

from PySide6 import QtWidgets
from PySide6.QtCore import Qt

from config.settings import Settings
from core.models import ItemStatus
from ui.main_window import MainWindow

VALID_1 = "https://www.youtube.com/watch?v=aaaaaaaaaaa"
VALID_2 = "https://www.youtube.com/watch?v=bbbbbbbbbbb"
VALID_3 = "https://www.youtube.com/watch?v=ccccccccccc"


def make_window(qtbot, tmp_path) -> MainWindow:
    settings = Settings(
        output_dir=str(tmp_path / "output"),
        history_path=str(tmp_path / "history.json"),
    )
    window = MainWindow(settings)
    qtbot.addWidget(window)
    return window


def type_url(qtbot, window, text: str, row_index: int = 0):
    row = window.url_panel._rows[row_index]
    row.edit.setText(text)
    qtbot.wait(450)


def wait_count(qtbot, window, count: int) -> None:
    qtbot.waitUntil(lambda: window.queue.count() == count, timeout=5000)


def _install_blocking_worker(monkeypatch) -> None:
    """Worker that stays busy until cancellation, to reproduce the stuck-link bug."""
    import ui.main_window as mw

    class BlockingDownloader:
        def download(self, item, cancel_event=None, on_progress=None, on_status=None, on_info=None):
            if on_status:
                on_status("FETCHING")
            while cancel_event is not None and not cancel_event.is_set():
                time.sleep(0.01)
            from core.downloader import DownloadFailure

            raise DownloadFailure("CANCELLED")

    class BlockingWorker(mw.DownloadWorker):
        def __init__(self, items, settings, ffmpeg_path=""):
            super().__init__(
                items,
                settings,
                ffmpeg_path,
                downloader_factory=lambda: BlockingDownloader(),
            )

    monkeypatch.setattr(mw, "DownloadWorker", BlockingWorker)


def test_cancel_all_unlocks_links_immediately(qtbot, tmp_path, monkeypatch):
    _install_blocking_worker(monkeypatch)
    window = make_window(qtbot, tmp_path)
    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)

    window.start_download(single=True)
    assert window.url_panel._locked
    assert not window.url_panel.clear_button.isEnabled()

    window.cancel_all()

    assert not window.url_panel._locked
    assert window.url_panel.clear_button.isEnabled()
    assert window.url_panel._rows[0].remove.isEnabled()
    assert not window.url_panel._rows[0].edit.isReadOnly()

    window.url_panel.clear_all()
    assert window.url_panel.row_count == 1
    assert window.url_panel._rows[0].edit.text() == ""
    assert window.queue.count() == 0

    qtbot.waitUntil(lambda: window._worker is None, timeout=5000)
    assert not window.url_panel._locked


def test_cancel_single_item_unlocks_links_immediately(qtbot, tmp_path, monkeypatch):
    _install_blocking_worker(monkeypatch)
    window = make_window(qtbot, tmp_path)
    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)
    item_id = window.queue.items()[0].id

    window.start_download(single=True)
    assert window.url_panel._locked

    window.cancel_item(item_id)

    assert not window.url_panel._locked
    window.url_panel._rows[0].remove.click()
    assert window.url_panel._rows[0].edit.text() == ""
    assert window.queue.count() == 0

    qtbot.waitUntil(lambda: window._worker is None, timeout=5000)
    assert not window.url_panel._locked


def test_app_name_displayed_in_window_header_and_tray(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    assert window.windowTitle() == "YouTube Audio Downloader"
    assert any(
        label.text() == "YouTube Audio Downloader"
        for label in window.findChildren(QtWidgets.QLabel)
    )
    assert window.tray.toolTip() == "YouTube Audio Downloader"


def test_two_column_workspace_layout(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    assert window.main_splitter.orientation() == Qt.Horizontal
    assert window.main_splitter.count() == 2
    assert window.single_button.objectName() == "primary"
    assert window.all_button.objectName() == "success"
    assert not window.single_button.isEnabled()


def test_fluent_design_widgets_and_dark_theme(qtbot, tmp_path):
    from qfluentwidgets import (
        CardWidget,
        PrimaryPushButton,
        PushButton as FluentPushButton,
        TabWidget,
        isDarkTheme,
    )

    window = make_window(qtbot, tmp_path)
    assert isDarkTheme()
    assert isinstance(window.single_button, PrimaryPushButton)
    assert isinstance(window.all_button, FluentPushButton)
    assert isinstance(window.tabs, TabWidget)
    assert isinstance(window.url_panel, CardWidget)


def test_tabs_have_no_close_or_add_buttons(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    assert not window.tabs.tabsClosable()
    assert window.tabs.tabBar.tabItem(0).closeButton.isHidden()
    assert window.tabs.tabBar.tabItem(1).closeButton.isHidden()
    assert window.tabs.tabBar.addButton.isHidden()

    # Switching tabs must still work normally.
    window.tabs.setCurrentIndex(1)
    assert window.tabs.currentIndex() == 1
    assert window.tabs.stackedWidget.currentWidget() is window.history_panel
    window.tabs.setCurrentIndex(0)
    assert window.tabs.stackedWidget.currentWidget() is window.queue_panel


def test_theme_toggle_switches_between_dark_and_light(qtbot, tmp_path, monkeypatch):
    from qfluentwidgets import isDarkTheme

    monkeypatch.setattr(
        Settings, "save", lambda self, path=None: tmp_path / "settings.json"
    )
    window = make_window(qtbot, tmp_path)
    assert isDarkTheme()
    assert window.settings.theme == "dark"
    assert not window.theme_button.icon().isNull()

    window.theme_button.click()
    assert not isDarkTheme()
    assert window.settings.theme == "light"

    window.theme_button.click()
    assert isDarkTheme()
    assert window.settings.theme == "dark"


def test_queue_card_shows_single_line_title_and_hides_empty_thumb(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)
    item_id = window.queue.items()[0].id
    card = window.queue_panel._cards[item_id]

    # No metadata yet: one line with the URL and a compact card (no thumb).
    assert card.title_label.toolTip() == VALID_1
    assert not hasattr(card, "url_label")
    assert card.thumb.isHidden()
    assert card.progress.isHidden()
    assert card.meta_label.isHidden()

    window._on_item_meta(item_id, "ชื่อวิดีโอตัวอย่าง", 95.0, "")

    card = window.queue_panel._cards[item_id]
    assert card.title_label.toolTip() == "ชื่อวิดีโอตัวอย่าง"
    item = window.queue.get(item_id)
    assert item is not None
    assert item.title == "ชื่อวิดีโอตัวอย่าง"
    assert item.duration == 95.0


def test_settings_dialog_uses_fluent_controls(qtbot, tmp_path, monkeypatch):
    from config.settings import Settings
    from ui.settings_dialog import SettingsDialog

    settings = Settings(
        output_dir=str(tmp_path / "out"),
        history_path=str(tmp_path / "history.json"),
        quality=192,
    )
    monkeypatch.setattr(
        Settings, "save", lambda self, path=None: tmp_path / "settings.json"
    )

    host = QtWidgets.QWidget()
    qtbot.addWidget(host)
    host.resize(900, 700)
    host.show()

    dialog = SettingsDialog(settings, host)
    qtbot.addWidget(dialog)
    assert dialog.quality_combo.count() == 4
    assert dialog.quality_combo.currentData() == 192

    dialog.quality_combo.setCurrentIndex(dialog.quality_combo.findData(320))
    dialog.output_edit.setText(str(tmp_path / "out2"))
    dialog.notify_check.setChecked(False)
    dialog.apply_settings()

    assert settings.quality == 320
    assert settings.notifications is False
    assert settings.output_dir == str(tmp_path / "out2")


def test_single_url_enables_both_download_buttons(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    assert not window.single_button.isEnabled()
    assert not window.all_button.isEnabled()

    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)

    assert window.single_button.isEnabled()
    assert window.all_button.isEnabled()


def test_multiple_urls_disable_single_button(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)
    window.url_panel.add_button.click()

    type_url(qtbot, window, VALID_2, row_index=1)
    wait_count(qtbot, window, 2)

    assert not window.single_button.isEnabled()
    assert window.all_button.isEnabled()


def test_invalid_duplicate_and_empty_urls(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)

    type_url(qtbot, window, "not a url")
    assert window.queue.count() == 0
    assert "ไม่ถูกต้อง" in window.notice_label.text()

    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)
    window.url_panel.add_button.click()
    type_url(qtbot, window, "https://youtu.be/aaaaaaaaaaa", row_index=1)
    assert window.queue.count() == 1
    assert "ซ้ำ" in window.notice_label.text()

    window.url_panel._rows[1].edit.clear()
    qtbot.wait(450)
    window.url_panel._rows[0].edit.clear()
    qtbot.wait(450)
    assert window.queue.count() == 0
    assert not window.single_button.isEnabled()
    assert not window.all_button.isEnabled()


def test_completed_item_clears_url_and_queue_but_keeps_history(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    type_url(qtbot, window, VALID_1)
    wait_count(qtbot, window, 1)
    item_id = window.queue.items()[0].id
    window._batch_ids = [item_id]

    mp3 = tmp_path / "output" / "song.mp3"
    mp3.parent.mkdir(parents=True, exist_ok=True)
    mp3.write_bytes(b"fake mp3")

    window._on_item_finished(item_id, str(mp3), 9, "Song", 120.0, "")

    assert window.queue.count() == 0
    assert window.url_panel.row_count == 1
    assert window.url_panel._rows[0].edit.text() == ""
    history = window.history.load()
    assert len(history) == 1
    assert history[0]["status"] == "Completed"
    assert "1 / 1" in window.queue_panel.overall_label.text()


def test_queue_order_and_cancel_status(qtbot, tmp_path):
    window = make_window(qtbot, tmp_path)
    for index, url in enumerate([VALID_1, VALID_2, VALID_3]):
        if index:
            window.url_panel.add_button.click()
        type_url(qtbot, window, url, row_index=index)
    wait_count(qtbot, window, 3)
    assert [item.url for item in window.queue.items()] == [VALID_1, VALID_2, VALID_3]

    first_id = window.queue.items()[0].id
    card = window.queue_panel._cards[first_id]
    card.cancel_button.click()
    assert window.queue.get(first_id).status == ItemStatus.CANCELLED

    window.url_panel.clear_button.click()
    qtbot.wait(200)
    assert window.queue.count() == 0
    assert window.url_panel.row_count == 1
