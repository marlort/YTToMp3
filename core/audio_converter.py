"""FFmpeg discovery, validation and MP3 conversion."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

from utils.logger import get_logger

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
TIME_RE = re.compile(r"time=(\d+):(\d+):([\d.]+)")


class FFmpegNotFoundError(RuntimeError):
    pass


class ConversionError(RuntimeError):
    pass


def _candidate_paths(explicit: str = "") -> list[Path]:
    paths: list[Path] = []
    if explicit:
        candidate = Path(explicit).expanduser()
        if candidate.is_dir():
            candidate = candidate / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        paths.append(candidate)
    found = shutil.which("ffmpeg")
    if found:
        paths.append(Path(found))
    localappdata = os.environ.get("LOCALAPPDATA")
    if localappdata:
        base = Path(localappdata) / "Microsoft" / "WinGet" / "Packages"
        paths.extend(base.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe"))
        paths.extend(Path(localappdata).glob("Programs/**/ffmpeg/bin/ffmpeg.exe"))
    paths.extend(
        [
            Path(r"C:\ffmpeg\bin\ffmpeg.exe"),
            Path(r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"),
            Path("/usr/bin/ffmpeg"),
            Path("/usr/local/bin/ffmpeg"),
        ]
    )
    return paths


def find_ffmpeg(explicit: str = "") -> str:
    """Return a usable ffmpeg executable path or an empty string."""
    for candidate in _candidate_paths(explicit):
        try:
            if not candidate.is_file():
                continue
            result = subprocess.run(
                [str(candidate), "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=8,
                creationflags=CREATE_NO_WINDOW,
            )
            if result.returncode == 0 and b"ffmpeg version" in result.stdout.lower():
                return str(candidate)
        except (OSError, subprocess.SubprocessError):
            continue
    return ""


def ffmpeg_version(executable: str) -> str:
    if not executable:
        return ""
    try:
        result = subprocess.run(
            [executable, "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=8,
            text=True,
            errors="replace",
            creationflags=CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.splitlines()[0] if result.stdout else ""


def convert_to_mp3(
    input_path: str | Path,
    output_path: str | Path,
    bitrate: int,
    ffmpeg_path: str,
    duration: float | None = None,
    cancel_event: threading.Event | None = None,
    on_progress=None,
) -> Path:
    """Convert an audio file to MP3. Raises FFmpegNotFoundError/ConversionError."""
    executable = ffmpeg_path or find_ffmpeg()
    if not executable or not Path(executable).is_file():
        raise FFmpegNotFoundError(
            "ไม่พบ FFmpeg ในระบบ กรุณาติดตั้ง FFmpeg หรือระบุตำแหน่งใน Settings"
        )
    source, target = Path(input_path), Path(output_path)
    if not source.is_file():
        raise ConversionError(f"ไม่พบไฟล์ต้นทางสำหรับแปลง: {source.name}")
    target.parent.mkdir(parents=True, exist_ok=True)

    command = [
        executable,
        "-hide_banner",
        "-loglevel", "error",
        "-stats",
        "-nostdin",
        "-i", str(source),
        "-vn",
        "-map_metadata", "0",
        "-codec:a", "libmp3lame",
        "-b:a", f"{int(bitrate)}k",
        "-id3v2_version", "3",
        "-y",
        str(target),
    ]
    logger = get_logger()
    logger.info("ffmpeg convert: %s -> %s @ %sk", source.name, target.name, bitrate)
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            bufsize=1,
            creationflags=CREATE_NO_WINDOW,
        )
    except OSError as exc:
        raise ConversionError(f"ไม่สามารถเริ่ม FFmpeg ได้: {exc}") from exc

    errors: list[str] = []
    assert process.stderr is not None
    for line in process.stderr:
        if cancel_event is not None and cancel_event.is_set():
            process.terminate()
            process.wait(timeout=5)
            raise ConversionError("CANCELLED")
        line = line.strip()
        match = TIME_RE.search(line)
        if match and duration and on_progress:
            seconds = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + float(match.group(3))
            on_progress(min(99.0, seconds / duration * 100.0))
        if line and not line.startswith("frame="):
            errors.append(line)
    code = process.wait()
    if code != 0:
        tail = "\n".join(errors[-8:])
        raise ConversionError(f"FFmpeg แปลงไฟล์ไม่สำเร็จ (code {code}): {tail}")
    if not target.exists() or target.stat().st_size == 0:
        raise ConversionError("FFmpeg ไม่ได้สร้างไฟล์ MP3 ที่มีข้อมูล")
    return target
