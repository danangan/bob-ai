import pytest

from coding_agent.core.models import TaskRequest, TaskStatus
from coding_agent.core.worker import run_task

TASK = TaskRequest(instruction="Fix the bug", repo="owner/repo", model="model-a")


class FakeAgent:
    def __init__(self):
        self.calls = []

    def start_task(self, *args):
        self.calls.append(args)
        return "done"


@pytest.mark.parametrize(
    "task_status", [TaskStatus.PENDING, TaskStatus.SUCCESS, TaskStatus.FAILED]
)
def test_delete_task(client, task_store, task_status):
    task_store.statuses["id"] = task_status
    response = client.delete("/tasks/id")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/tasks/id").status_code == 404


def test_running_task_cannot_be_deleted(client, task_store):
    task_store.statuses["id"] = TaskStatus.RUNNING
    assert client.delete("/tasks/id").status_code == 409
    assert client.get("/tasks/id").status_code == 200


def test_deleting_a_missing_task_returns_404(client):
    assert client.delete("/tasks/id").status_code == 404


def test_worker_skips_deleted_task(task_store):
    agent = FakeAgent()
    assert run_task("id", TASK, agent, task_store) is None
    assert agent.calls == []


def test_worker_runs_existing_task(task_store):
    task_store.statuses["id"] = TaskStatus.PENDING
    agent = FakeAgent()
    assert run_task("id", TASK, agent, task_store) == "done"
    assert agent.calls == [("id", "Fix the bug", "owner/repo", "main", "model-a")]
    assert task_store.statuses["id"] == TaskStatus.SUCCESS
