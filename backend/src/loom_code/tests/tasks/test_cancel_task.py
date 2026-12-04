import os
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Thread

import pytest
from sqlalchemy.exc import OperationalError

from loom_code.core.tasks.models import RunStatus, TaskRequest, TaskStatus
from loom_code.core.tasks.run_store import RunStore
from loom_code.core.tasks.store import TaskStore
from loom_code.core.worker.run_process import execute_run

REQUEST = TaskRequest(instruction="Fix the bug", repo="owner/repo", model="model-a")

# Starts a command like the agent does, then waits for it
RUN_COMMAND = """
import pathlib, subprocess, sys
from sqlalchemy.exc import OperationalError
child = subprocess.Popen(["bash", "-lc", "sleep 300 & sleep 300; true"])
pathlib.Path(sys.argv[1]).write_text(str(child.pid))
child.wait()
"""


@pytest.fixture
def tasks(tmp_path):
    return TaskStore(tmp_path / "tasks.db")


@pytest.fixture
def runs(tmp_path):
    return RunStore(tmp_path / "tasks.db")


@pytest.fixture
def run(tasks, runs):
    tasks.create_task(REQUEST)
    return runs.start_next_run()


def statuses(tasks, runs, run):
    """The task's and run's status, which should match."""
    latest = runs.list_runs(run.task_id, 1)["items"][0]
    assert latest["id"] == run.id
    return tasks.get_task(run.task_id)["status"], latest["status"]


def wait_until(condition, timeout=15.0):
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.05)


def group_members(group):
    result = subprocess.run(
        ["ps", "-axo", "pgid=,stat="], capture_output=True, text=True, check=True
    )
    rows = [line.split() for line in result.stdout.splitlines()]
    return [row for row in rows if row[0] == str(group) and row[1][0] != "Z"]


def test_pending_task_is_cancelled_immediately_and_never_runs(tasks, runs):
    task_id = tasks.create_task(REQUEST)
    assert tasks.cancel_task(task_id)
    assert tasks.get_task(task_id)["status"] == TaskStatus.CANCELLED
    assert runs.start_next_run() is None
    assert not tasks.cancel_task(task_id)


def test_cancelling_a_queued_retry_restores_the_latest_runs_status(tasks, runs, run):
    runs.finish_run(run.id, RunStatus.FAILED, "broken")
    tasks.retry_task(run.task_id)
    assert tasks.cancel_task(run.task_id)
    assert statuses(tasks, runs, run) == (TaskStatus.FAILED, TaskStatus.FAILED)
    assert runs.start_next_run() is None


def test_running_task_stays_locked_until_it_has_stopped(tasks, runs, run):
    assert tasks.cancel_task(run.task_id)
    assert tasks.cancel_task(run.task_id)
    cancelling = (TaskStatus.CANCELLING, TaskStatus.CANCELLING)
    assert statuses(tasks, runs, run) == cancelling
    assert not tasks.delete_task(run.task_id)
    assert not tasks.retry_task(run.task_id)

    assert runs.list_unfinished_runs() == [run.id]
    runs.end_interrupted_runs("interrupted")
    assert runs.list_unfinished_runs() == []
    cancelled = (TaskStatus.CANCELLED, TaskStatus.CANCELLED)
    assert statuses(tasks, runs, run) == cancelled
    assert [log["type"] for log in runs.get_logs(run.id)] == ["cancelled"]
    assert tasks.retry_task(run.task_id)
    assert runs.start_next_run().task_id == run.task_id


def test_finished_tasks_cannot_be_cancelled(tasks, runs):
    for finished in (TaskStatus.SUCCESS, TaskStatus.FAILED):
        tasks.create_task(REQUEST)
        run = runs.start_next_run()
        runs.finish_run(run.id, finished, "done")
        assert not tasks.cancel_task(run.task_id)
        assert statuses(tasks, runs, run) == (finished, finished)
    assert not tasks.cancel_task("missing")


def test_a_task_is_either_started_or_cancelled(tasks, runs):
    for _ in range(10):
        task_id = tasks.create_task(REQUEST)
        with ThreadPoolExecutor(2) as pool:
            start = pool.submit(runs.start_next_run)
            assert pool.submit(tasks.cancel_task, task_id).result()
        started = start.result() is not None
        expected = TaskStatus.CANCELLING if started else TaskStatus.CANCELLED
        assert tasks.get_task(task_id)["status"] == expected
        runs.end_interrupted_runs("next")


def test_cancelling_kills_the_run_and_its_commands(tasks, runs, run, tmp_path):
    pid_file = tmp_path / "pid"
    at_discard = []

    def discard(id):
        members = group_members(group)
        at_discard.append((id, members, *statuses(tasks, runs, run)))

    thread = Thread(
        target=execute_run,
        args=(
            run.id,
            [sys.executable, "-c", RUN_COMMAND, str(pid_file)],
            runs,
            discard,
        ),
    )
    thread.start()
    wait_until(lambda: pid_file.exists() and pid_file.read_text())
    group = os.getpgid(int(pid_file.read_text()))
    assert group != os.getpgrp()
    assert len(group_members(group)) >= 3

    tasks.cancel_task(run.task_id)
    thread.join(10)
    assert not thread.is_alive()
    # It isn't shown as cancelled until everything has stopped
    cancelling = TaskStatus.CANCELLING
    assert at_discard == [(run.id, [], cancelling, cancelling)]
    cancelled = (TaskStatus.CANCELLED, TaskStatus.CANCELLED)
    assert statuses(tasks, runs, run) == cancelled


def test_result_is_kept_if_the_run_finishes_first(runs, run, tmp_path):
    script = (
        "import sys; from pathlib import Path\n"
        "from loom_code.core.tasks.run_store import RunStore\n"
        "RunStore(Path(sys.argv[1])).finish_run(sys.argv[2], 'success', 'done')\n"
    )
    discarded = []
    command = [sys.executable, "-c", script, str(tmp_path / "tasks.db"), run.id]
    execute_run(run.id, command, runs, discarded.append)
    saved = runs.list_runs(run.task_id, 1)["items"][0]
    assert (saved["status"], saved["result"]) == (TaskStatus.SUCCESS, "done")
    assert discarded == []


def test_crashed_run_fails_even_if_its_sandbox_cannot_be_deleted(runs, run):
    def discard(id):
        raise RuntimeError("limactl failed")

    execute_run(run.id, [sys.executable, "-c", "raise SystemExit(3)"], runs, discard)
    saved = runs.list_runs(run.task_id, 1)["items"][0]
    assert saved["status"] == TaskStatus.FAILED
    assert "exit code 3" in saved["result"]


def test_database_errors_do_not_stop_a_run(runs, run, monkeypatch, tmp_path):
    def fail(run_id):
        raise OperationalError(None, None, Exception("database is locked"))

    monkeypatch.setattr(runs, "is_cancelling", fail)
    done = tmp_path / "done"
    script = f"import time; time.sleep(1.5); open({str(done)!r}, 'w')"
    execute_run(run.id, [sys.executable, "-c", script], runs, print)
    assert done.exists()


def test_run_process_stops_with_its_commands_if_the_worker_dies(tmp_path):
    pid_file = tmp_path / "pid"
    script = (
        "import sys; from loom_code import sidecar\n"
        "sidecar._watch_stdin(sidecar._kill_group)\n" + RUN_COMMAND
    )
    process = subprocess.Popen(
        [sys.executable, "-c", script, str(pid_file)],
        stdin=subprocess.PIPE,
        start_new_session=True,
    )
    wait_until(lambda: pid_file.exists() and pid_file.read_text())
    assert process.poll() is None

    assert process.stdin
    process.stdin.close()
    assert process.wait(10) == -signal.SIGKILL
    wait_until(lambda: not group_members(process.pid))


@pytest.mark.parametrize("task_status", [TaskStatus.PENDING, TaskStatus.RUNNING])
def test_cancel_api(client, task_store, task_status):
    task_store.statuses["id"] = task_status
    assert client.post("/tasks/id/cancel").status_code == 202


def test_cancel_api_rejects_finished_and_missing_tasks(client, task_store):
    assert client.post("/tasks/id/cancel").status_code == 404
    task_store.statuses["id"] = TaskStatus.SUCCESS
    assert client.post("/tasks/id/cancel").status_code == 409


def test_a_run_past_its_timeout_is_killed_and_fails(tasks, runs, run, tmp_path):
    pid_file = tmp_path / "pid"
    at_discard = []

    def discard(id):
        at_discard.append((id, group_members(group)))

    thread = Thread(
        target=execute_run,
        args=(
            run.id,
            [sys.executable, "-c", RUN_COMMAND, str(pid_file)],
            runs,
            discard,
        ),
        kwargs={"timeout_minutes": 0.02},
    )
    thread.start()
    wait_until(lambda: pid_file.exists() and pid_file.read_text())
    group = os.getpgid(int(pid_file.read_text()))
    thread.join(10)
    assert not thread.is_alive()
    assert at_discard == [(run.id, [])]
    saved = runs.list_runs(run.task_id, 1)["items"][0]
    assert saved["status"] == TaskStatus.FAILED
    assert saved["result"] == (
        "Stopped after the 0.02-minute timeout. You can change it in the task's advanced"
        " settings."
    )
