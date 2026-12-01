import pytest
from langchain.messages import AIMessage, HumanMessage
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from pydantic import ValidationError

from coding_agent.core.agent.agent import Agent
from coding_agent.core.sandbox.workspace import WorkspaceSandboxProvider
from coding_agent.core.settings.models import LLMConfig
from coding_agent.core.tasks.models import RunStatus, TaskRequest
from coding_agent.core.tasks.run_store import RunStore
from coding_agent.core.tasks.store import TaskStore
from coding_agent.core.worker.worker import do_run

CUSTOM = "You write haikus. Use {braces} and {repo} as they are."
GIT_TOOLS = {"run_github_command", "call_github_api"}


@pytest.fixture
def seen():
    """What the model was given."""
    return {}


@pytest.fixture
def agent(monkeypatch, tmp_path, seen):
    class Model(GenericFakeChatModel):
        def bind_tools(self, tools, **kwargs):
            seen["tools"] = {t.name for t in tools if hasattr(t, "name")}
            return self

        def _generate(self, messages, *args, **kwargs):
            seen["system"], seen["human"] = messages[0].text, messages[1].text
            return super()._generate(messages, *args, **kwargs)

    monkeypatch.setattr(
        "coding_agent.core.agent.agent.init_chat_model",
        lambda **kwargs: Model(messages=iter([AIMessage("done")])),
    )
    return Agent(
        get_llm_config=lambda: LLMConfig.model_validate(
            {"api_url": "http://localhost", "api_key": "x"}
        ),
        model_name="model",
        context_window=32_768,
        git_helper=None,  # ty: ignore[invalid-argument-type]
        get_sandbox_provider=lambda: WorkspaceSandboxProvider(tmp_path),
    )


def test_tasks_open_a_pull_request_by_default(agent, seen):
    agent.start_task("id", "Fix", "owner/repo", "dev")
    assert "Open a pull request" in seen["system"]
    assert seen["human"] == "Repository: owner/repo\nBase branch: dev\n\nTask:\nFix"
    assert GIT_TOOLS <= seen["tools"]


def test_custom_prompt_without_a_repo(agent, seen, tmp_path):
    tasks, runs = TaskStore(tmp_path / "test.db"), RunStore(tmp_path / "test.db")
    request = TaskRequest(instruction="Write one", system_prompt=f" {CUSTOM} ")
    task_id = tasks.create_task(request)
    run = runs.start_next_run()
    assert run == runs.get_run_input(run.id)
    do_run(run, agent, runs)

    assert runs.list_runs(task_id, 1)["items"][0]["status"] == RunStatus.SUCCESS
    assert seen["system"].startswith(f"{CUSTOM}\n\n")
    assert "create_sandbox" in seen["system"]
    assert WorkspaceSandboxProvider.instructions in seen["system"]
    assert "pull request" not in seen["system"]
    assert seen["human"] == "Task:\nWrite one"
    assert "run_command" in seen["tools"]
    assert not GIT_TOOLS & seen["tools"]
    assert runs.get_logs(run.id)[0]["content"].startswith(CUSTOM)


def test_custom_prompt_with_a_repo(agent, seen):
    agent.start_task("id", "Review it", "owner/repo", "dev", system_prompt=CUSTOM)
    assert seen["system"].startswith(CUSTOM)
    assert "git clone https://github.com/owner/repo.git" in seen["system"]
    assert "base branch, dev." in seen["system"]
    assert "Open a pull request against" not in seen["system"]
    assert "Only commit, push" in seen["system"]
    assert GIT_TOOLS <= seen["tools"]


@pytest.mark.parametrize("repo", [None, "owner/repo"])
def test_chat_agent_is_a_senior_engineer(agent, seen, repo):
    agent.reply("chat", [HumanMessage("Hi")], repo, repo and "main", "model", print)
    assert seen["system"].startswith("You are a senior software engineer")
    assert ("when the user asks you to" in seen["system"]) == (repo is not None)
    assert ("pull" in seen["system"]) == (repo is not None)


def test_repo_is_only_optional_with_a_system_prompt(client, task_store):
    def create(**body):
        response = client.post("/tasks", json={"instruction": "Fix", **body})
        return response.status_code

    assert create() == create(system_prompt=" ") == 422
    assert create(system_prompt="a" * 20_001) == 422
    assert task_store.tasks == []
    assert create(repo="o/r") == create(system_prompt="Be brief") == 202
    assert create(repo="o/r", system_prompt="Be brief") == 202
    with pytest.raises(ValidationError, match="Choose a repository, or enter a"):
        TaskRequest(instruction="Fix")


def test_tasks_without_a_repo_can_be_searched(tmp_path):
    tasks = TaskStore(tmp_path / "test.db")
    request = TaskRequest(instruction="Write a haiku", system_prompt="Be brief")
    task_id = tasks.create_task(request)
    for search in ("", "haiku"):
        assert tasks.list_tasks(10, 0, search)["items"][0]["id"] == task_id
    assert tasks.list_tasks(10, 0, "owner")["total"] == 0
