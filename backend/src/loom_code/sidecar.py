"""Runs the API or worker for the desktop app, or a run for the worker.

It stops when the app or worker closes stdin, unless it's a service, which logs to a file
and runs until it gets a signal."""

import multiprocessing
import os
import signal
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

from loom_code.service_log import log_to

LAUNCHER_POLL_SECONDS = 0.5


def _stop():
    os.kill(os.getpid(), signal.SIGTERM)


def _kill_group():
    # Runs have their own group, which includes their commands
    os.killpg(os.getpgrp(), signal.SIGKILL)


def _watch_launcher():
    """PyInstaller's launcher is the process that launchd knows. If launchd kills it,
    such as when this takes too long to stop, this process would keep running."""
    launcher = os.getppid()

    def watch():
        while os.getppid() == launcher:
            time.sleep(LAUNCHER_POLL_SECONDS)
        _kill_group()

    threading.Thread(target=watch, daemon=True).start()


def _on_eof(fd: int, stop: Callable[[], None]):
    while os.read(fd, 1024):
        pass
    stop()


def _watch_stdin(stop: Callable[[], None]):
    # Keep the pipe from commands the agent runs, which could wait on it for input
    fd = os.dup(0)
    devnull = os.open(os.devnull, os.O_RDONLY)
    os.dup2(devnull, 0)
    os.close(devnull)
    threading.Thread(target=_on_eof, args=(fd, stop), daemon=True).start()


def main():
    match sys.argv[1:]:
        case ["api" | "worker"]:
            _watch_stdin(_stop)
        case ["api" | "worker", "--service", log_file]:
            _watch_launcher()
            log_to(Path(log_file))
        case ["run", _]:
            _watch_stdin(_kill_group)
        case _:
            sys.exit("usage: sidecar api|worker [--service <log file>] | run <id>")

    # Slow to import, so the app may already have closed
    match sys.argv[1]:
        case "api":
            from loom_code.api import api

            api()
        case "worker":
            from loom_code.worker import worker

            worker()
        case "run":
            from loom_code.worker import run

            run(sys.argv[2])


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
