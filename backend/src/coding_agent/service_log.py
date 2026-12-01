"""Logging for a service, which can run for weeks."""

import os
import shutil
import sys
import threading
import time
from pathlib import Path

MAX_BYTES = 10_000_000
CHECK_SECONDS = 60


def rotate(path: Path):
    if path.stat().st_size <= MAX_BYTES:
        return
    shutil.copy(path, path.with_suffix(".old.log"))
    # Not renamed, since this process and its runs have it open. They append, so they
    # continue from the new end.
    os.truncate(path, 0)


def _keep_rotating(path: Path):
    while True:
        try:
            rotate(path)
        except OSError as e:
            print(f"Could not rotate {path}: {e}", file=sys.stderr)
        time.sleep(CHECK_SECONDS)


def log_to(path: Path):
    """Sends this process's output, and that of the processes it starts, to the file."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    os.fchmod(fd, 0o600)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    os.close(fd)
    threading.Thread(target=_keep_rotating, args=(path,), daemon=True).start()
