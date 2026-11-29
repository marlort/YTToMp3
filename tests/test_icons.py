"""Icon asset is really used instead of the generated fallback."""
from __future__ import annotations

from PySide6.QtGui import QColor, QImage, QPixmap

from ui import icons


def test_icon_asset_is_loadable(qtbot):
    path = icons.icon_path()
    assert path.is_file()
    assert not QPixmap(str(path)).isNull()


def test_make_app_icon_reads_the_asset(qtbot, tmp_path, monkeypatch):
    fake = tmp_path / "app_icon.ico"
    image = QImage(64, 64, QImage.Format_ARGB32)
    image.fill(QColor("#ff0000"))
    image.save(str(fake), "PNG")
    monkeypatch.setattr(icons, "icon_path", lambda: fake)

    pixmap = icons.make_app_icon(32)

    assert not pixmap.isNull()
    assert pixmap.toImage().pixelColor(16, 16) == QColor("#ff0000")
