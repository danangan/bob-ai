import pytest
from fastapi.testclient import TestClient

from coding_agent.core.api import create_app
from coding_agent.core.git.github import GitHubUnavailableError
from coding_agent.core.llm import LLMUnavailableError
from coding_agent.core.models import Repository, TaskStatus

collect_ignore = ["evals"]

DEFAULT_MODEL = "default-model"


class FakeQueue:
    def __init__(self):
        self.jobs = []

    async def add(self, job_name, payload):
        self.jobs.append(payload)

    async def close(self):
        pass


class FakeTaskStore:
    def __init__(self):
        self.tasks = []
        self.statuses = {}

    def create_task(self, task):
        self.tasks.append(task)
        return "task-id"

    def get_task(self, task_id):
        if task_id not in self.statuses:
            return None
        return {"id": task_id, "status": self.statuses[task_id]}

    def update_task(self, task_id, status, result=None):
        if task_id not in self.statuses:
            return False
        self.statuses[task_id] = status
        return True

    def delete_task(self, task_id):
        if self.statuses.get(task_id, TaskStatus.RUNNING) == TaskStatus.RUNNING:
            return False
        del self.statuses[task_id]
        return True

    def list_tasks(self, limit):
        return []

    def close(self):
        pass


class FakeLLMClient:
    error = None
    models = ("model-a", "model-b", DEFAULT_MODEL)

    def list_models(self):
        if self.error:
            raise LLMUnavailableError(self.error)
        return list(self.models)

    def close(self):
        pass


class FakeRepositoryLister:
    error = None

    def list_repositories(self):
        if self.error:
            raise GitHubUnavailableError(self.error)
        return [Repository(full_name="owner/repo", default_branch="master")]


@pytest.fixture
def queue():
    return FakeQueue()


@pytest.fixture
def task_store():
    return FakeTaskStore()


@pytest.fixture
def llm_client():
    return FakeLLMClient()


@pytest.fixture
def repository_lister():
    return FakeRepositoryLister()


@pytest.fixture
def client(queue, task_store, llm_client, repository_lister):
    with TestClient(
        create_app(queue, task_store, llm_client, repository_lister, DEFAULT_MODEL)
    ) as test_client:
        yield test_client
