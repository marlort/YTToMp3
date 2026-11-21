"""Core download tests including a real local HTTP audio download."""
from __future__ import annotations

import http.server
import socketserver
import subprocess
import threading
from pathlib import Path

import pytest

from config.settings import Settings
from core.audio_converter import FFmpegNotFoundError, find_ffmpeg
from core.downloader import DownloadFailure, YouTubeDownloader
from core.models import DownloadItem
from utils.paths import unique_path


@pytest.fixture(scope="module")
def ffmpeg() -> str:
    path = find_ffmpeg()
    if not path:
        pytest.skip("FFmpeg not installed")
    return path


@pytest.fixture
def local_audio_server(ffmpeg, tmp_path):
    """Generate a real WAV file and serve it over localhost (permitted content)."""
    wav = tmp_path / "sample.wav"
    subprocess.run(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi",
            "-i", "sine=frequency=440:duration=2", "-ac", "1", "-ar", "22050", str(wav),
        ],
        check=True,
    )

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(tmp_path), **kwargs)

        def log_message(self, *_args):
            pass

    server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/sample.wav"
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)


@pytest.mark.integration
def test_real_download_creates_playable_mp3(local_audio_server, ffmpeg, tmp_path):
    settings = Settings(output_dir=str(tmp_path / "out"), ffmpeg_path=ffmpeg)
    downloader = YouTubeDownloader(settings)
    item = DownloadItem(url=local_audio_server)
    result = downloader.download(item)

    assert result.output_path.is_file()
    assert result.output_path.suffix == ".mp3"
    assert result.output_path.stat().st_size > 1000
    assert result.size == result.output_path.stat().st_size

    probe = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(result.output_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    assert "Audio: mp3" in probe.stdout


@pytest.mark.integration
def test_download_does_not_overwrite_existing_file(local_audio_server, ffmpeg, tmp_path):
    settings = Settings(output_dir=str(tmp_path / "out"), ffmpeg_path=ffmpeg)
    first = YouTubeDownloader(settings).download(DownloadItem(url=local_audio_server))
    second = YouTubeDownloader(settings).download(DownloadItem(url=local_audio_server))
    assert first.output_path != second.output_path
    assert first.output_path.is_file() and second.output_path.is_file()


def test_unreachable_url_gives_friendly_error(ffmpeg, tmp_path):
    settings = Settings(output_dir=str(tmp_path / "out"), ffmpeg_path=ffmpeg)
    item = DownloadItem(url="http://127.0.0.1:9/missing.mp3")
    with pytest.raises(DownloadFailure) as exc:
        YouTubeDownloader(settings).download(item)
    assert "เชื่อมต่อ" in exc.value.message


def test_missing_ffmpeg_is_reported(local_audio_server, tmp_path, monkeypatch):
    from core.downloader import MediaInfo

    monkeypatch.setattr(
        YouTubeDownloader,
        "fetch_info",
        lambda self, url: MediaInfo("sample", 2.0, "", url),
    )
    settings = Settings(
        output_dir=str(tmp_path / "out"),
        ffmpeg_path=str(tmp_path / "does-not-exist" / "ffmpeg.exe"),
    )
    with pytest.raises(DownloadFailure) as exc:
        YouTubeDownloader(settings).download(DownloadItem(url=local_audio_server))
    assert "FFmpeg" in exc.value.message


def test_unique_path_never_overwrites(tmp_path):
    first = unique_path(tmp_path, "my/song:name", ".mp3")
    first.write_text("x", encoding="utf-8")
    second = unique_path(tmp_path, "my/song:name", ".mp3")
    assert first != second
    assert "my song name" in first.name
    assert second.name.endswith(" (1).mp3")
