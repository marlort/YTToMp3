"""Sequential and cancellation behaviour of the download worker."""
from __future__ import annotations

from pathlib import Path

from config.settings import Settings
from core.downloader import DownloadResult, MediaInfo
from core.models import DownloadItem
from workers.download_worker import DownloadWorker


class FakeDownloader:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.calls: list[str] = []

    def download(self, item, cancel_event=None, on_progress=None, on_status=None):
        self.calls.append(item.url)
        if on_status:
            on_status("FETCHING")
        if on_progress:
            on_progress(50.0, 1000.0, 500, 1000)
        if cancel_event and cancel_event.is_set():
            from core.downloader import DownloadFailure

            raise DownloadFailure("การดาวน์โหลดถูกยกเลิก")
        if on_status:
            on_status("DOWNLOADING")
        path = self.folder / f"{item.id}.mp3"
        path.write_bytes(b"ID3fake-audio")
        return DownloadResult(path, len(b"ID3fake-audio"), MediaInfo("Fake", 1.0, "", item.url))


def make_items() -> list[DownloadItem]:
    return [
        DownloadItem(url=f"https://www.youtube.com/watch?v={'a' * 10}{n}")
        for n in "abc"
    ]


def test_worker_processes_items_in_order(qtbot, tmp_path):
    settings = Settings(output_dir=str(tmp_path / "out"))
    items = make_items()
    finished: list[str] = []
    worker = DownloadWorker(items, settings, downloader_factory=lambda: FakeDownloader(tmp_path))
    worker.sig_item_finished.connect(lambda item_id, *_: finished.append(item_id))
    worker.finished.connect(worker.deleteLater)

    with qtbot.waitSignal(worker.sig_batch_done, timeout=10000):
        worker.start()

    assert finished == [item.id for item in items]


def test_worker_cancels_target_item(qtbot, tmp_path):
    settings = Settings(output_dir=str(tmp_path / "out"))
    items = make_items()
    cancelled: list[str] = []
    finished: list[str] = []
    worker = DownloadWorker(items, settings, downloader_factory=lambda: FakeDownloader(tmp_path))
    worker.sig_item_cancelled.connect(lambda item_id: cancelled.append(item_id))
    worker.sig_item_finished.connect(lambda item_id, *_: finished.append(item_id))
    worker.finished.connect(worker.deleteLater)
    worker.cancel_item(items[0].id)

    with qtbot.waitSignal(worker.sig_batch_done, timeout=10000):
        worker.start()

    assert cancelled == [items[0].id]
    assert finished == [items[1].id, items[2].id]
