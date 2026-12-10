"""Lightweight startup timing log for diagnosing slow Aging launches."""
from __future__ import annotations

import os
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

_STARTED_AT = time.perf_counter()
_LOCK = threading.Lock()


def get_startup_log_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return Path(base) / "AgingYield" / "startup_profile.log"


def reset_startup_log() -> None:
    """Start a fresh profile log for this application process."""
    global _STARTED_AT
    _STARTED_AT = time.perf_counter()
    path = get_startup_log_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"Aging startup profile | {datetime.now().isoformat(timespec='seconds')}\n",
            encoding="utf-8",
        )
    except Exception:
        pass


def log_startup(stage: str, detail: str = "") -> None:
    """Append one low-overhead timing record; never interrupt app startup."""
    elapsed = time.perf_counter() - _STARTED_AT
    line = (
        f"{datetime.now().isoformat(timespec='milliseconds')}"
        f" | +{elapsed:8.3f}s | {stage}"
    )
    if detail:
        line += f" | {detail}"
    try:
        path = get_startup_log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with _LOCK:
            with path.open("a", encoding="utf-8") as stream:
                stream.write(line + "\n")
    except Exception:
        pass
