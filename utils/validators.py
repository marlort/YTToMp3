"""URL validation utilities.

Only syntactically valid http(s) URLs are accepted. YouTube URLs receive extra
checks so mistyped watch links do not silently enter the download queue.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "www.youtube-nocookie.com",
    "youtube-nocookie.com",
    "youtu.be",
    "www.youtu.be",
}

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
PLAYLIST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{10,}$")


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    url: str = ""
    reason: str = ""
    is_youtube: bool = False
    video_id: str = ""


def _clean_host(host: str) -> str:
    return host.lower().rstrip(".").lstrip(".")


def validate_url(raw: str) -> ValidationResult:
    """Validate and normalize a user supplied URL."""
    if raw is None:
        return ValidationResult(False, reason="URL ว่างเปล่า")
    text = str(raw).strip()
    if not text:
        return ValidationResult(False, reason="URL ว่างเปล่า")
    if any(ch.isspace() for ch in text):
        return ValidationResult(False, reason="URL มีช่องว่างไม่ถูกต้อง")
    if "://" not in text and re.match(r"^(?:www\.|m\.|music\.)?[\w.-]+\.[a-z]{2,}(?:/|$)", text, re.I):
        text = "https://" + text
    parsed = urlparse(text)
    if parsed.scheme.lower() not in {"http", "https"}:
        return ValidationResult(False, reason="URL ต้องเริ่มด้วย http:// หรือ https://")
    if not parsed.netloc or not parsed.hostname:
        return ValidationResult(False, reason="ไม่พบชื่อโดเมนใน URL")
    if parsed.username or parsed.password:
        return ValidationResult(False, reason="URL ไม่ควรมีข้อมูลบัญชีผู้ใช้")
    host = _clean_host(parsed.hostname)
    if not re.match(r"^[a-z0-9.-]+\.[a-z]{2,}$", host) and host not in {"localhost"}:
        # IP addresses (used by local test servers) are acceptable too.
        if not re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", host):
            return ValidationResult(False, reason="รูปแบบโดเมนไม่ถูกต้อง")

    normalized = text
    if host not in YOUTUBE_HOSTS:
        return ValidationResult(True, normalized, "", False, "")

    video_id = ""
    path = parsed.path.rstrip("/")
    if host in {"youtu.be", "www.youtu.be"}:
        video_id = path.lstrip("/").split("/")[0]
    elif path in {"/watch", "/embed", "/v", "/shorts", "/live"}:
        video_id = _query_param(parsed.query, "v")
        if not video_id and path in {"/shorts", "/live", "/embed", "/v"}:
            parts = [p for p in path.split("/") if p]
            video_id = parts[-1] if parts else ""
    else:
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            video_id = parts[1]

    has_playlist = bool(_query_param(parsed.query, "list"))
    if video_id:
        if not VIDEO_ID_RE.match(video_id):
            return ValidationResult(False, reason="YouTube Video ID ไม่ถูกต้อง")
        normalized = f"https://www.youtube.com/watch?v={video_id}"
        if has_playlist:
            normalized += f"&list={_query_param(parsed.query, 'list')}"
    elif has_playlist:
        list_id = _query_param(parsed.query, "list")
        if not PLAYLIST_ID_RE.match(list_id):
            return ValidationResult(False, reason="YouTube Playlist ID ไม่ถูกต้อง")
    elif path:
        # Channel / user / handle pages are valid source URLs too.
        pass
    else:
        return ValidationResult(False, reason="URL YouTube ไม่มีวิดีโอหรือรายการเพลง")

    return ValidationResult(True, normalized, "", True, video_id)


def _query_param(query: str, name: str) -> str:
    for part in query.split("&"):
        key, sep, value = part.partition("=")
        if sep and key == name:
            return value.split("#")[0]
    return ""


def normalize_url(raw: str) -> str:
    """Return normalized URL for an input, or an empty string when invalid."""
    result = validate_url(raw)
    return result.url if result.valid else ""
