"""Central application logger."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from config.settings import default_log_dir

_LOGGER: logging.Logger | None = None


def setup_logger(log_dir: str | Path | None = None, level: int = logging.INFO) -> logging.Logger:
    global _LOGGER
    if _LOGGER is not None:
        return _LOGGER
    target = Path(log_dir) if log_dir else default_log_dir()
    target.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("yt_audio_downloader")
    logger.setLevel(level)
    logger.propagate = False
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(threadName)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        target / "download.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)
    stream = logging.StreamHandler()
    stream.setFormatter(fmt)
    logger.addHandler(stream)
    _LOGGER = logger
    return logger


def get_logger() -> logging.Logger:
    return _LOGGER or setup_logger()
