import pytest

from coding_agent.core.models import RunStatus, TaskRequest, TaskStatus
from coding_agent.core.store.run import RunStore
from coding_agent.core.store.task import TaskStore


def request(instruction="Fix the bug"):
    return TaskRequest(instruction=instruction, repo="owner/repo", model="model-a")


@pytest.fixture
def path(tmp_path):
    return tmp_path / "new-folder" / "tasks.db"


@pytest.fixture
def store(path):
    return TaskStore(path)


def test_tasks_persist(store, path):
    task_id = store.create_task(request())
    task = TaskStore(path).get_task(task_id)
    expected = request().model_dump() | {"timezone": None, "next_run_at": None}
    assert task | expected == task
    assert task["status"] == TaskStatus.PENDING
    assert task["created_at"].endswith("+00:00")


def test_missing_task(store):
    assert store.get_task("missing") is None
    assert not store.delete_task("missing")
    assert not store.retry_task("missing")


def test_tasks_are_paged_newest_first(store):
    assert store.list_tasks(2) == {"items": [], "total": 0}
    ids = [store.create_task(request()) for _ in range(3)][::-1]
    for offset, expected in [(0, ids[:2]), (2, ids[2:]), (4, [])]:
        page = store.list_tasks(2, offset)
        assert [task["id"] for task in page["items"]] == expected
        assert page["total"] == 3


def test_tasks_api_pages(client, task_store):
    assert client.get("/tasks").json() == {"items": [], "total": 0}
    client.get("/tasks?limit=5&offset=10")
    assert task_store.task_pages == [(10, 0), (5, 10)]
    assert client.get("/tasks?limit=0").status_code == 422
    assert client.get("/tasks?offset=-1").status_code == 422


def test_running_task_cannot_be_deleted_until_finished(store, path):
    runs = RunStore(path)
    task_id = store.create_task(request())
    run = runs.start_next_run()
    assert run
    assert not store.delete_task(task_id)
    runs.finish_run(run.id, RunStatus.SUCCESS, "done")
    assert store.delete_task(task_id)


def test_only_failed_or_cancelled_tasks_can_be_retried(store, path):
    runs = RunStore(path)
    task_id = store.create_task(request())
    assert not store.retry_task(task_id)
    for status, can_retry in [
        (TaskStatus.FAILED, True),
        (TaskStatus.CANCELLED, True),
        (TaskStatus.SUCCESS, False),
    ]:
        run = runs.start_next_run()
        assert run
        assert not store.retry_task(task_id)
        runs.finish_run(run.id, status, "result")
        assert store.retry_task(task_id) == can_retry
        assert not store.retry_task(task_id)
