"""Application-wide logging configuration (file + console)."""
from __future__ import annotations

import logging

from config.settings import settings


def configure_logging() -> None:
    root = logging.getLogger()
    if getattr(root, "_nexus_configured", False):
        return
    settings.ensure_dirs()
    level = getattr(logging, settings.log_level, logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        file_handler = logging.FileHandler(settings.logs_dir / "app.log", encoding="utf-8")
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:  # pragma: no cover - read-only filesystem fallback
        pass
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root.addHandler(stream_handler)
    root.setLevel(level)
    root._nexus_configured = True  # type: ignore[attr-defined]
