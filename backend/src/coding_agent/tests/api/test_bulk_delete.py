import pytest

from coding_agent.core.api.bulk_delete import bulk_delete
from coding_agent.core.chats.models import ChatRequest
from coding_agent.core.tasks.models import TaskRequest, TaskStatus
from coding_agent.core.tasks.run_store import RunStore
from coding_agent.core.tasks.store import TaskStore


def test_running_tasks_are_kept(tmp_path):
    tasks, runs = TaskStore(tmp_path / "test.db"), RunStore(tmp_path / "test.db")
    request = TaskRequest(instruction="Fix", repo="owner/repo")
    running, pending, other = [tasks.create_task(request) for _ in range(3)]
    run = runs.start_next_run()
    assert run and run.task_id == running

    ids = [pending, running, "missing", pending]
    result = bulk_delete(ids, tasks.delete_task, lambda id: bool(tasks.get_task(id)))
    assert result.kept == [running]
    assert {t["id"] for t in tasks.list_tasks(10)["items"]} == {running, other}
    assert runs.get_run_input(run.id)


def test_chats_api(client, chat_store):
    running, pending, other = [
        chat_store.create_chat(ChatRequest(message=message), "model-a")
        for message in ("one", "two", "three")
    ]
    assert chat_store.claim_reply().chat_id == running
    ids = [running, pending, "missing"]
    response = client.post("/chats/bulk-delete", json={"ids": ids})
    assert (response.status_code, response.json()) == (200, {"kept": [running]})
    assert {c["id"] for c in chat_store.list_chats(10)["items"]} == {running, other}


def test_tasks_api(client, task_store):
    task_store.statuses = {"done": TaskStatus.SUCCESS, "busy": TaskStatus.RUNNING}
    response = client.post("/tasks/bulk-delete", json={"ids": ["done", "busy", "x"]})
    assert (response.status_code, response.json()) == (200, {"kept": ["busy"]})
    assert list(task_store.statuses) == ["busy"]


@pytest.mark.parametrize("path", ["/tasks", "/chats"])
def test_number_of_ids_is_limited(client, path):
    for ids in ([], ["x"] * 101):
        response = client.post(f"{path}/bulk-delete", json={"ids": ids})
        assert response.status_code == 422
