import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from coding_agent.core.models import TaskRequest, TaskStatus
from coding_agent.core.store.run import RunStore
from coding_agent.core.store.task import TaskStore

REQUEST = TaskRequest(instruction="Fix the bug", repo="owner/repo", model="model-a")

# Before runs and schedules
OLD_SCHEMA = """
CREATE TABLE tasks (
    id TEXT PRIMARY KEY, instruction TEXT NOT NULL, repo TEXT NOT NULL,
    base_branch TEXT NOT NULL, model TEXT, status TEXT NOT NULL, result TEXT,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE logs (id TEXT NOT NULL, log TEXT NOT NULL CHECK (json_valid(log)));
CREATE INDEX logs_id ON logs (id);
"""


@pytest.fixture
def path(tmp_path):
    return tmp_path / "tasks.db"


@pytest.fixture
def tasks(path):
    return TaskStore(path)


@pytest.fixture
def runs(path):
    return RunStore(path)


def contents(logs):
    return [log["content"] for log in logs]


def test_task_has_the_status_of_its_latest_run(tasks, runs):
    task_id = tasks.create_task(REQUEST)
    assert runs.list_runs(task_id, 10) == {"items": [], "total": 0}

    ids = []
    for status in (TaskStatus.FAILED, TaskStatus.SUCCESS):
        run = runs.start_next_run()
        ids.append(run.id)
        assert run == runs.get_run(run.id)
        assert tasks.get_task(task_id)["status"] == TaskStatus.RUNNING
        runs.finish_run(run.id, status, f"{status} result")
        assert tasks.get_task(task_id)["status"] == status
        tasks.retry_task(task_id)

    newest, oldest = runs.list_runs(task_id, 10)["items"]
    assert [newest["id"], oldest["id"]] == ids[::-1]
    assert (newest["status"], oldest["status"]) == ("success", "failed")
    assert (newest["result"], oldest["result"]) == ("success result", "failed result")
    assert newest["finished_at"] >= newest["started_at"] > oldest["started_at"]


def test_runs_are_paged_newest_first(tasks, runs):
    task_id, other = tasks.create_task(REQUEST), tasks.create_task(REQUEST)
    ids = []
    for _ in range(5):
        run = runs.start_next_run()
        assert run.task_id == task_id
        runs.finish_run(run.id, TaskStatus.FAILED, "broken")
        ids.insert(0, run.id)
        tasks.retry_task(task_id)

    pages = [runs.list_runs(task_id, 2, offset) for offset in (0, 2, 4, 6)]
    assert [[run["id"] for run in page["items"]] for page in pages] == [
        ids[:2],
        ids[2:4],
        ids[4:],
        [],
    ]
    assert {page["total"] for page in pages} == {5}
    assert runs.list_runs(other, 2)["total"] == 0


def test_each_run_has_its_own_logs(tasks, runs):
    task_id = tasks.create_task(REQUEST)
    first = runs.start_next_run()
    for content in ("a", "b"):
        runs.add_log(first.id, {"type": "ai", "content": content})
    runs.finish_run(first.id, TaskStatus.FAILED, "broken")
    tasks.retry_task(task_id)
    second = runs.start_next_run()
    runs.add_log(second.id, {"type": "ai", "content": "c"})

    logs = runs.get_logs(first.id)
    assert contents(logs) == ["a", "b", "broken"]
    assert contents(runs.get_logs(first.id, logs[0]["seq"])) == ["b", "broken"]
    assert contents(runs.get_logs(second.id)) == ["c"]


def test_deleting_a_task_deletes_its_runs_and_logs(tasks, runs):
    kept = None
    for _ in range(2):
        task_id = tasks.create_task(REQUEST)
        run = runs.start_next_run()
        runs.finish_run(run.id, TaskStatus.FAILED, "broken")
        kept = kept or run
    assert tasks.delete_task(task_id)
    assert runs.get_run(run.id) is None
    assert runs.get_logs(run.id) == []
    assert runs.list_runs(task_id, 10)["total"] == 0
    assert contents(runs.get_logs(kept.id)) == ["broken"]


def test_a_finished_run_cannot_change(tasks, runs):
    task_id = tasks.create_task(REQUEST)
    run = runs.start_next_run()
    runs.finish_run(run.id, TaskStatus.SUCCESS, "done")
    runs.finish_run(run.id, TaskStatus.FAILED, "late")
    assert len(runs.end_interrupted_runs("late")) == 0
    assert runs.list_runs(task_id, 1)["items"][0]["result"] == "done"
    assert tasks.get_task(task_id)["status"] == TaskStatus.SUCCESS


def test_starts_oldest_first_and_skips_deleted_tasks(tasks, runs):
    ids = [tasks.create_task(REQUEST) for _ in range(3)]
    assert tasks.delete_task(ids[0])
    assert runs.start_next_run().task_id == ids[1]
    assert runs.start_next_run().task_id == ids[2]
    assert runs.start_next_run() is None


def test_concurrent_starts_never_run_the_same_task(tasks, runs):
    ids = {tasks.create_task(REQUEST) for _ in range(20)}
    with ThreadPoolExecutor(8) as pool:
        started = list(pool.map(lambda _: runs.start_next_run(), range(30)))
    task_ids = [run.task_id for run in started if run]
    assert len(task_ids) == 20
    assert set(task_ids) == ids


def test_runs_api(client, task_store):
    assert client.get("/tasks/id/runs").status_code == 404
    task_store.statuses["id"] = TaskStatus.SUCCESS
    assert client.get("/tasks/id/runs").json() == {"items": [], "total": 0}
    client.get("/tasks/id/runs?limit=5&offset=10")
    assert task_store.run_pages == [("id", 10, 0), ("id", 5, 10)]
    assert client.get("/tasks/id/runs?limit=0").status_code == 422
    assert client.get("/tasks/id/runs?offset=-1").status_code == 422


@pytest.fixture
def old_db(path):
    """Returns a function that runs SQL like a version without runs would."""

    def execute(sql, *args):
        with sqlite3.connect(path) as conn:
            conn.execute(sql, args)

    with sqlite3.connect(path) as conn:
        conn.executescript(OLD_SCHEMA)
    for id, status, result, logs in [
        ("success", "success", "done", 2),
        ("failed", "failed", "broken", 0),
        ("running", "running", None, 1),
        ("retried", "pending", None, 1),
        ("pending", "pending", None, 0),
    ]:
        execute(
            "INSERT INTO tasks VALUES (?, 'Fix', 'o/r', 'main', 'm', ?, ?, '1', '2')",
            id,
            status,
            result,
        )
        for i in range(logs):
            log = f'{{"type": "ai", "content": "{id} {i}"}}'
            execute("INSERT INTO logs VALUES (?, ?)", id, log)
    return execute


def test_old_tasks_get_a_run_with_their_result_and_logs(old_db, path):
    for _ in range(2):  # Also when it's opened again
        tasks, runs = TaskStore(path), RunStore(path)
        for id, status, result in [
            ("success", "success", "done"),
            ("failed", "failed", "broken"),
            ("running", "running", None),
            ("retried", "failed", None),
        ]:
            page = runs.list_runs(id, 10)
            assert page["total"] == 1
            assert (
                page["items"][0] | {"status": status, "result": result}
                == (page["items"][0])
            )
        assert runs.list_runs("pending", 10)["total"] == 0
        assert contents(runs.get_logs("success")) == ["success 0", "success 1"]
        assert tasks.get_task("success")["status"] == TaskStatus.SUCCESS
        assert tasks.get_task("retried")["status"] == TaskStatus.PENDING


def test_old_databases_can_be_opened_by_both_processes_at_once(old_db, path):
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda i: (TaskStore, RunStore)[i % 2](path), range(16)))
    assert RunStore(path).list_runs("success", 10)["total"] == 1


def test_result_of_an_old_worker_that_finishes_after_the_update_is_kept(old_db, path):
    tasks, runs = TaskStore(path), RunStore(path)
    log = '{"type": "ai", "content": "late"}'
    old_db("INSERT INTO logs (id, log) VALUES ('running', ?)", log)
    old_db("UPDATE tasks SET status = 'success', result = 'PR' WHERE id = 'running'")

    # What the new worker does once the old one has stopped
    assert len(runs.end_interrupted_runs("interrupted")) == 0
    run = runs.list_runs("running", 10)["items"][0]
    assert (run["status"], run["result"]) == (TaskStatus.SUCCESS, "PR")
    assert run["finished_at"]
    assert contents(runs.get_logs("running")) == ["running 0", "late"]
    assert tasks.get_task("running")["status"] == TaskStatus.SUCCESS


def test_old_task_that_never_finished_fails(old_db, path):
    runs = RunStore(path)
    assert len(runs.end_interrupted_runs("interrupted")) == 1
    run = runs.list_runs("running", 10)["items"][0]
    assert (run["status"], run["result"]) == (TaskStatus.FAILED, "interrupted")


def test_old_tasks_can_run_again(old_db, path):
    tasks, runs = TaskStore(path), RunStore(path)
    tasks.retry_task("failed")
    started = {runs.start_next_run().task_id for _ in range(3)}
    assert started == {"failed", "retried", "pending"}
    assert runs.list_runs("failed", 10)["total"] == 2
