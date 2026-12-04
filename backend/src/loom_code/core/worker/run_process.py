"""Does each run in its own process, so it can be cancelled at any point."""

import logging
import os
import signal
import subprocess
import time
from collections.abc import Callable

from sqlalchemy.exc import SQLAlchemyError

from ..tasks.run_store import RunStore

logger = logging.getLogger(__name__)

POLL_SECONDS = 1


def _kill(process: subprocess.Popen):
    """Also kills the commands it's running, which are in the same process group."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError, PermissionError:
        # It just exited. macOS raises PermissionError if it hasn't been waited for.
        pass
    process.wait()


def _is_cancelling(run_id: str, run_store: RunStore) -> bool:
    try:
        return run_store.is_cancelling(run_id)
    except SQLAlchemyError:
        logger.exception("Could not check if run %s was cancelled", run_id)
        return False


def execute_run(
    run_id: str,
    command: list[str],
    run_store: RunStore,
    discard_sandbox: Callable[[str], None],
    timeout_minutes: float | None = None,
):
    """Waits for the command, which must save the run's result, and kills it if the
    run is cancelled or takes longer than timeout_minutes. The command must also stop
    when its stdin closes, which happens if this process dies."""
    deadline = (
        None if timeout_minutes is None else time.monotonic() + timeout_minutes * 60
    )
    timed_out = False
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        # Its own process group, which also keeps Ctrl+C from interrupting the run
        start_new_session=True,
    )
    try:
        # Not wait(), which would close stdin
        while process.poll() is None:
            if _is_cancelling(run_id, run_store):
                break
            if deadline is not None and time.monotonic() >= deadline:
                timed_out = True
                break
            try:
                process.wait(POLL_SECONDS)
            except subprocess.TimeoutExpired:
                pass
    finally:
        if process.returncode is None:
            _kill(process)
        if process.stdin:
            process.stdin.close()

    if process.returncode != 0:
        try:
            discard_sandbox(run_id)
        except Exception:
            logger.exception("Failed to delete the sandbox of run %s", run_id)
    # Does nothing if it saved its result. There are no other unfinished runs.
    run_store.end_interrupted_runs(
        f"Stopped after the {timeout_minutes:g}-minute timeout. You can change it in the"
        " task's advanced settings."
        if timed_out
        else f"The run's process stopped unexpectedly (exit code {process.returncode})"
    )
