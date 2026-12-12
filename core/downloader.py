"""yt-dlp based download engine. Only downloads content the source permits."""
from __future__ import annotations

import shutil
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError as YtDlpDownloadError

from config.settings import Settings
from core.audio_converter import FFmpegNotFoundError, convert_to_mp3
from core.models import DownloadItem
from utils.logger import get_logger
from utils.paths import unique_path

logger = get_logger()

class _YdlLogger:
    """Minimal yt-dlp logger adapter."""

    def debug(self, msg: str) -> None:
        logger.debug("yt-dlp: %s", msg)

    def info(self, msg: str) -> None:
        logger.debug("yt-dlp: %s", msg)

    def warning(self, msg: str) -> None:
        logger.warning("yt-dlp: %s", msg)

    def error(self, msg: str) -> None:
        logger.error("yt-dlp: %s", msg)


RIGHTS_KEYWORDS = (
    "sign in to confirm",
    "private video",
    "this video is private",
    "members-only",
    "members only",
    "video unavailable",
    "not available in your country",
    "blocked it in your country",
    "copyright",
    "age-confirm",
    "age confirmation",
    "invidious",
    "this content isn't available",
    "content isn't available",
    "removed by the uploader",
    "account has been terminated",
    "requires authentication",
    "you must be logged in",
    "quota exceeded",
)
NETWORK_KEYWORDS = (
    "unable to download",
    "connection",
    "timed out",
    "timeout",
    "name or service not known",
    "nodename nor servname",
    "tunnel connection",
    "ssl",
    "remote end closed",
    "max retries",
    "http error 5",
    "http error 4",
    "unsupported url",
    "no video formats found",
    "failed to resolve",
    "network is unreachable",
)
DISK_KEYWORDS = ("no space left", "not enough space", "disk full")


class DownloadFailure(Exception):
    def __init__(
        self,
        message: str,
        detail: str = "",
        is_rights_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail
        self.is_rights_error = is_rights_error


@dataclass
class MediaInfo:
    title: str
    duration: float | None
    thumbnail: str
    webpage_url: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MediaInfo":
        thumbnails = data.get("thumbnails") or []
        thumb = data.get("thumbnail") or ""
        if not thumb and thumbnails:
            thumb = thumbnails[-1].get("url", "")
        return cls(
            title=str(data.get("title") or ""),
            duration=data.get("duration"),
            thumbnail=str(thumb),
            webpage_url=str(data.get("webpage_url") or data.get("url") or ""),
        )


@dataclass
class DownloadResult:
    output_path: Path
    size: int
    media_info: MediaInfo


def friendly_error(exc: BaseException) -> DownloadFailure:
    """Translate low level exceptions into friendly, localized messages."""
    text = f"{type(exc).__name__}: {exc}"
    lower = text.lower()
    if isinstance(exc, FFmpegNotFoundError):
        return DownloadFailure(str(exc), text)
    if "cancelled" in lower or isinstance(exc, (KeyboardInterrupt,)):
        return DownloadFailure("การดาวน์โหลดถูกยกเลิก", text)
    for keyword in RIGHTS_KEYWORDS:
        if keyword in lower:
            return DownloadFailure(
                "เนื้อหานี้ไม่อนุญาตให้ดาวน์โหลด หรือต้องเข้าสู่ระบบ/มีสิทธิ์เข้าถึง "
                "โปรแกรมจะไม่พยายามหลบเลี่ยงข้อจำกัดของแหล่งเนื้อหา",
                text,
                True,
            )
    for keyword in DISK_KEYWORDS:
        if keyword in lower:
            return DownloadFailure("พื้นที่จัดเก็บไม่เพียงพอ กรุณาเปลี่ยนโฟลเดอร์ปลายทาง", text)
    if "permission denied" in lower or "being used by another process" in lower:
        return DownloadFailure("ไฟล์ถูกใช้งานอยู่หรือไม่มีสิทธิ์เขียน กรุณาปิดโปรแกรมอื่นแล้วลองใหม่", text)
    for keyword in NETWORK_KEYWORDS:
        if keyword in lower:
            return DownloadFailure("ไม่สามารถเชื่อมต่ออินเทอร์เน็ตหรือแหล่งเนื้อหาได้ กรุณาตรวจสอบการเชื่อมต่อ", text)
    return DownloadFailure("ดาวน์โหลดไม่สำเร็จ", text)


class YouTubeDownloader:
    """Sequential, cooperative-cancellable downloader using yt-dlp + FFmpeg."""

    def __init__(self, settings: Settings, ffmpeg_path: str = "") -> None:
        self.settings = settings
        self.ffmpeg_path = ffmpeg_path or settings.ffmpeg_path
        self._tmp_dir = Path(settings.output_dir) / ".download_tmp"

    def _base_options(self) -> dict[str, Any]:
        output = Path(self.settings.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        tmp = self._tmp_dir
        tmp.mkdir(parents=True, exist_ok=True)
        return {
            "quiet": True,
            "no_warnings": False,
            "noplaylist": True,
            "geo_bypass": False,
            "socket_timeout": 20,
            "retries": 2,
            "fragment_retries": 2,
            "ffmpeg_location": self.ffmpeg_path or None,
            "logger": _YdlLogger(),
        }

    def close(self) -> None:
        pass

    def fetch_info(self, url: str) -> MediaInfo:
        try:
            with YoutubeDL(self._base_options()) as ydl:
                info = ydl.extract_info(url, download=False)
        except YtDlpDownloadError as exc:
            raise friendly_error(exc) from exc
        except Exception as exc:  # noqa: BLE001 - external library boundary
            raise friendly_error(exc) from exc
        if not info:
            raise DownloadFailure("ไม่พบข้อมูลของวิดีโอจาก URL นี้")
        if isinstance(info, list):
            info = info[0] if info else {}
        availability = str(info.get("availability") or "public").lower()
        if availability not in {"public", "unlisted"}:
            raise DownloadFailure(
                "เนื้อหานี้ไม่ได้เผยแพร่แบบสาธารณะหรือไม่มีสิทธิ์ให้ดาวน์โหลด",
                f"availability={availability}",
                True,
            )
        if info.get("live_status") == "is_live":
            raise DownloadFailure("ไม่รองรับการดาวน์โหลดวิดีโอถ่ายทอดสด", "live stream")
        return MediaInfo.from_dict(info)

    def download(
        self,
        item: DownloadItem,
        cancel_event: threading.Event | None = None,
        on_progress: Callable[[float, float, int, int], None] | None = None,
        on_status: Callable[[str], None] | None = None,
        on_info: Callable[[MediaInfo], None] | None = None,
    ) -> DownloadResult:
        """Fetch info, download best audio, convert to MP3. Returns result."""
        try:
            self._check_storage()
            if on_status:
                on_status("FETCHING")
            info = self.fetch_info(item.url)
            if cancel_event and cancel_event.is_set():
                raise DownloadFailure("การดาวน์โหลดถูกยกเลิก")
            if on_info:
                on_info(info)

            output = Path(self.settings.output_dir)
            token = uuid.uuid4().hex
            outtmpl = str(output / ".download_tmp" / f"dl_{token}.%(ext)s")
            options = self._base_options()
            options["outtmpl"] = {"default": outtmpl}
            options["progress_hooks"] = [
                self._make_progress_hook(on_progress, cancel_event)
            ]

            if on_status:
                on_status("DOWNLOADING")
            with YoutubeDL(options) as ydl:
                ydl.extract_info(item.url, download=True)
            if cancel_event and cancel_event.is_set():
                raise DownloadFailure("การดาวน์โหลดถูกยกเลิก")

            downloaded = self._find_downloaded_file(token, self._tmp_dir)
            if downloaded is None:
                raise DownloadFailure("ไม่พบไฟล์เสียงที่ดาวน์โหลดได้")

            target = unique_path(output, info.title or item.title or token)
            if on_status:
                on_status("CONVERTING")
            if on_progress:
                on_progress(99.0, 0.0, 0, 0)
            converted = convert_to_mp3(
                downloaded,
                target,
                self.settings.quality,
                self.ffmpeg_path,
                duration=info.duration,
                cancel_event=cancel_event,
            )
            if cancel_event and cancel_event.is_set():
                converted.unlink(missing_ok=True)
                raise DownloadFailure("การดาวน์โหลดถูกยกเลิก")
            return DownloadResult(converted, converted.stat().st_size, info)
        except DownloadFailure:
            raise
        except Exception as exc:  # noqa: BLE001 - external library boundary
            raise friendly_error(exc) from exc
        finally:
            self._cleanup_token(token if "token" in locals() else "")

    def _check_storage(self) -> None:
        output = Path(self.settings.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(output).free
        if free < 50 * 1024 * 1024:
            raise DownloadFailure("พื้นที่จัดเก็บไม่เพียงพอ (ต้องการอย่างน้อย 50 MB)", "low disk space")

    @staticmethod
    def _find_downloaded_file(token: str, tmp_dir: Path) -> Path | None:
        found = [
            p
            for p in tmp_dir.glob(f"dl_{token}.*")
            if p.is_file() and not p.name.endswith((".part", ".ytdl", ".frag"))
        ]
        return max(found, key=lambda p: p.stat().st_size) if found else None

    @staticmethod
    def _make_progress_hook(
        on_progress: Callable[[float, float, int, int], None] | None,
        cancel_event: threading.Event | None,
    ) -> Callable[[dict[str, Any]], None]:
        def hook(status: dict[str, Any]) -> None:
            if cancel_event and cancel_event.is_set():
                raise DownloadFailure("การดาวน์โหลดถูกยกเลิก")
            if not on_progress or status.get("status") != "downloading":
                return
            total = status.get("total_bytes") or status.get("total_bytes_estimate") or 0
            received = status.get("downloaded_bytes") or 0
            percent = (received / total * 100.0) if total else 0.0
            on_progress(min(99.0, percent), float(status.get("speed") or 0), received, total)

        return hook

    def _cleanup_token(self, token: str) -> None:
        if not token:
            return
        for path in self._tmp_dir.glob(f"dl_{token}.*"):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logger.debug("Could not remove temp file %s", path)
