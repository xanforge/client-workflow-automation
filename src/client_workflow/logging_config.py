"""Structured console + file logging; file logging is best-effort."""
from __future__ import annotations

import logging
import os
from pathlib import Path


def setup_logging(logs_dir: str | Path | None = None, level: int = logging.INFO) -> None:
    directory = Path(logs_dir) if logs_dir is not None else Path(os.getenv("LOGS_DIR", "logs"))
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    try:
        directory.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(directory / "xanflow.log", encoding="utf-8"))
    except OSError:
        pass  # e.g. read-only filesystem in a zipapp demo; console still works.
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=handlers,
        force=True,
    )
