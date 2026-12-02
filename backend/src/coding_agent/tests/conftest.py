from collections.abc import Generator
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)
from fastapi.testclient import TestClient

from coding_agent.core.api.app import create_app
from coding_agent.core.chats.store import ChatStore
from coding_agent.core.config import Config
from coding_agent.core.database.sqlite import SQLiteStore
from coding_agent.core.git.github import GitHubUnavailableError
from coding_agent.core.git.models import Repository
from coding_agent.core.integrations.manager import IntegrationManager
from coding_agent.core.integrations.registry import INTEGRATIONS
from coding_agent.core.integrations.store import InstanceStore
from coding_agent.core.llm import LLMUnavailableError
from coding_agent.core.settings.store import open_cipher, open_user_config_store
from coding_agent.core.skills.models import ExtractionResult, SkillImportError
from coding_agent.core.skills.store import SkillStore
from coding_agent.core.tasks.models import TaskStatus
from coding_agent.core.variables.store import VariableStore

collect_ignore = ["evals"]

DEFAULT_MODEL = "default-model"
API_TOKEN = "test-token"

APP_DATA_DIR = Config.model_fields["database_path"].default.parent


@pytest.fixture(scope="session", autouse=True)
def test_database_path() -> Generator[Path]:
    """Keeps tests and evals out of the app's DB. Config, including in subprocesses,
    uses this path instead, and opening a DB in the app's default folder fails."""
    open_store = SQLiteStore.__init__

    def open_test_store(self, path: Path, *args, **kwargs):
        if path.resolve().is_relative_to(APP_DATA_DIR.resolve()):
            raise RuntimeError(f"Tests can't open the app's database: {path}")
        open_store(self, path, *args, **kwargs)

    # Not tmp_path_factory, which would keep the evals' API key after the run
    with TemporaryDirectory(prefix="coding-agent-test-") as folder:
        path = Path(folder) / "test.db"
        with pytest.MonkeyPatch.context() as monkeypatch:
            monkeypatch.setenv("DATABASE_PATH", str(path))
            monkeypatch.setattr(SQLiteStore, "__init__", open_test_store)
            yield path


class FakeTaskStore:
    def __init__(self):
        self.tasks = []
        self.statuses = {}
        self.logs = []
        self.run_pages = []
        self.task_pages = []
        self.models = {}

    def create_task(self, task):
        self.tasks.append(task)
        return "task-id"

    def get_task(self, task_id):
        if task_id not in self.statuses:
            return None
        return {"id": task_id, "status": self.statuses[task_id]}

    def update_model(self, task_id, model):
        if task_id not in self.statuses:
            return False
        self.models[task_id] = model
        return True

    def retry_task(self, task_id):
        if self.statuses.get(task_id) in (
            TaskStatus.RUNNING,
            TaskStatus.CANCELLING,
            TaskStatus.PENDING,
        ):
            return False
        if task_id not in self.statuses:
            return False
        self.statuses[task_id] = TaskStatus.PENDING
        return True

    def cancel_task(self, task_id):
        if self.statuses.get(task_id) not in (TaskStatus.PENDING, TaskStatus.RUNNING):
            return False
        self.statuses[task_id] = TaskStatus.CANCELLING
        return True

    def delete_task(self, task_id):
        if self.statuses.get(task_id, TaskStatus.RUNNING) == TaskStatus.RUNNING:
            return False
        del self.statuses[task_id]
        return True

    def list_tasks(self, limit, offset, search, status, scheduled):
        self.task_pages.append((limit, offset, search, status, scheduled))
        return {"items": [], "total": 0}

    def get_run_input(self, run_id):
        return run_id if run_id == "run-id" else None

    def list_runs(self, task_id, limit, offset, status=None, order="desc"):
        self.run_pages.append((task_id, limit, offset))
        return {"items": [], "total": 0}

    def get_logs(self, run_id, after):
        return [log for log in self.logs if log["seq"] > after]


class FakeLLMClient:
    error = None
    models = ("model-a", "model-b", DEFAULT_MODEL)

    def list_models(self):
        if self.error:
            raise LLMUnavailableError(self.error)
        return list(self.models)


class FakeRepositoryLister:
    error = None

    def list_repositories(self):
        if self.error:
            raise GitHubUnavailableError(self.error)
        return [Repository(full_name="owner/repo", default_branch="master")]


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
def chat_store(tmp_path):
    return ChatStore(tmp_path / "test.db")


@pytest.fixture
def user_config_store(tmp_path):
    return open_user_config_store(tmp_path / "test.db")


@pytest.fixture
def variable_store(tmp_path):
    return VariableStore(tmp_path / "test.db", open_cipher(tmp_path / "test.db"))


@pytest.fixture
def integration_manager(tmp_path, variable_store):
    return IntegrationManager(
        INTEGRATIONS, InstanceStore(tmp_path / "test.db"), variable_store
    )


class FakeSkillExtractor:
    error = None

    def __init__(self):
        self.files = []

    def extract(self, files):
        if self.error:
            raise SkillImportError(self.error)
        self.files = files
        return ExtractionResult(skills=[], problems=["other.md: it's empty"])


@pytest.fixture
def skill_store(tmp_path):
    return SkillStore(tmp_path / "test.db")


@pytest.fixture
def skill_extractor():
    return FakeSkillExtractor()


@pytest.fixture(scope="session")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(scope="session")
def private_key(rsa_key):
    # The format GitHub uses
    return rsa_key.private_bytes(
        Encoding.PEM, PrivateFormat.TraditionalOpenSSL, NoEncryption()
    ).decode()


@pytest.fixture(scope="session")
def public_key(rsa_key):
    return (
        rsa_key.public_key()
        .public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )


@pytest.fixture
def client(
    task_store,
    chat_store,
    user_config_store,
    variable_store,
    integration_manager,
    skill_store,
    skill_extractor,
    llm_client,
    repository_lister,
):
    with TestClient(
        create_app(
            task_store,
            task_store,  # Also has the runs
            chat_store,
            user_config_store,
            variable_store,
            integration_manager,
            skill_store,
            skill_extractor,
            llm_client,
            repository_lister,
            DEFAULT_MODEL,
            API_TOKEN,
            allowed_hosts=["127.0.0.1"],
        ),
        base_url="http://127.0.0.1:8000",
        headers={"Authorization": f"Bearer {API_TOKEN}"},
    ) as test_client:
        yield test_client
