import fcntl
import logging
import signal
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

from ..agent.agent import Agent
from ..chats.replies import run_chats
from ..chats.store import ChatStore
from ..security.redaction import redact
from ..tasks.models import RunStatus
from ..tasks.run_store import RunInput, RunStore

logger = logging.getLogger(__name__)

# How often it looks for due and pending tasks when it's idle
SCAN_SECONDS = 60
STOP_CHECK_SECONDS = 1


@contextmanager
def worker_lock(path: Path) -> Generator[None]:
    """Allows one worker at a time. The OS releases the lock if the worker crashes."""
    with path.open("w") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            logger.info("Waiting for another worker to finish its task and stop")
            fcntl.flock(file, fcntl.LOCK_EX)
        yield


def do_run(run: RunInput, agent: Agent, run_store: RunStore):
    def on_log(log: dict):
        try:
            run_store.add_log(run.id, log)
        except Exception:
            # Logs are only for investigation, so they shouldn't fail the run
            logger.exception("Could not save a log of run %s", run.id)

    try:
        result = agent.start_task(
            # Not the task's ID, since each run needs an empty folder and its own VM
            run.id,
            run.instruction,
            run.repo,
            run.base_branch,
            lambda: run_store.get_task_model(run.task_id),
            repos=run.repos,
            system_prompt=run.system_prompt,
            on_log=on_log,
        )
    except Exception as e:
        logger.exception("Run %s failed", run.id)
        run_store.finish_run(run.id, RunStatus.FAILED, redact(str(e)))
    else:
        run_store.finish_run(run.id, RunStatus.SUCCESS, redact(result))


def run_worker(
    lock_path: Path,
    agent: Agent,
    run_store: RunStore,
    chat_store: ChatStore,
    execute_run: Callable[[RunInput], None],
    discard_sandbox: Callable[[str], None],
):
    """The agent only replies to chats. execute_run waits for a run to end."""
    with worker_lock(lock_path):
        # Their sandboxes are deleted before they're marked as ended. Otherwise, if this
        # worker stops in between, the next one wouldn't know about them.
        for id in [
            *run_store.list_unfinished_runs(),
            *chat_store.list_chats_with_running_reply(),
        ]:
            logger.warning("Run or reply in chat %s was interrupted", id)
            # Its VM may still be running, and would break the chat's next sandbox
            try:
                discard_sandbox(id)
            except Exception:
                logger.exception("Failed to delete the sandbox of %s", id)
        # Not retried, since a task may already have pushed a branch or opened a PR
        run_store.end_interrupted_runs("The worker stopped before this run finished")
        chat_store.fail_running_replies("The worker stopped before this reply finished")

        stopping = False

        # Lets the current task and reply finish. A plain flag, since setting a threading.Event
        # in a signal handler can deadlock.
        def stop(*_):
            nonlocal stopping
            stopping = True

        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, stop)

        # A separate thread, so chats don't wait for tasks
        chats = Thread(target=run_chats, args=(agent, chat_store, lambda: stopping))
        chats.start()
        logger.info("Worker ready")
        try:
            while not stopping:
                if run := run_store.start_next_run():
                    execute_run(run)
                    continue
                next_scan = time.monotonic() + SCAN_SECONDS
                while not stopping and time.monotonic() < next_scan:
                    time.sleep(STOP_CHECK_SECONDS)
        finally:
            stopping = True
            # Before the lock is released, so a new worker can't mark a running reply
            # as failed
            chats.join()
