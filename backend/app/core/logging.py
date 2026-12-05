"""Logging setup: console plus a rotating file under storage/logs."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def configure_logging(level: str, log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    if getattr(root, "_threadelle_configured", False):
        return
    root.setLevel(level.upper())
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter(_FORMAT))
    file_handler = RotatingFileHandler(log_dir / "backend.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(_FORMAT))
    root.addHandler(console)
    root.addHandler(file_handler)
    root._threadelle_configured = True  # type: ignore[attr-defined]
