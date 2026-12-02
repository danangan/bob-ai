import os
import signal
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from pydantic import Field

from loom_code.core.agent.agent import Agent
from loom_code.core.chats.models import ChatRequest, ReplyStatus
from loom_code.core.chats.replies import run_chats, run_reply
from loom_code.core.chats.store import ChatBusyError
from loom_code.core.sandbox.workspace import WorkspaceSandboxProvider
from loom_code.core.settings.models import LLMConfig
from loom_code.core.tasks.models import TaskRequest, TaskStatus
from loom_code.core.tasks.run_store import RunStore
from loom_code.core.tasks.store import TaskStore
from loom_code.core.worker.worker import do_run, run_worker
from loom_code.tests.conftest import DEFAULT_MODEL


def create(chat_store, message="Hi", **kwargs):
    return chat_store.create_chat(ChatRequest(message=message, **kwargs), "model-a")


def last(chat_store, chat_id):
    return chat_store.get_chat(chat_id)["messages"][-1]


class FakeAgent:
    """Replies with `reply()`, after adding a step. Titles are empty, so they're
    ignored, unless `title()` is given."""

    def __init__(self, reply=lambda: "Hello", title=lambda: ""):
        self.calls = []
        self.title_calls = []
        self._reply = reply
        self._title = title

    def reply(
        self,
        chat_id,
        messages,
        repo,
        base_branch,
        model,
        on_step,
        is_stopping=lambda: False,
        repos=None,
    ):
        self.calls.append((messages, repo, base_branch, model))
        on_step("run_command ls")
        return [*messages, AIMessage(self._reply())]

    def write_title(self, message, reply, model):
        self.title_calls.append((message, reply, model))
        return self._title()


def fail():
    raise RuntimeError("LLM is down")


def texts(messages):
    return [(m.type, m.text) for m in messages]


def test_reply_is_saved_and_the_agent_remembers_earlier_messages(chat_store):
    chat_id = create(chat_store, "Hi\nthere", repo="owner/repo")
    agent = FakeAgent()
    run_reply(chat_store.claim_reply(), agent, chat_store)

    chat = chat_store.get_chat(chat_id)
    assert (chat["title"], chat["repo"], chat["base_branch"]) == (
        "Hi",
        "owner/repo",
        "main",
    )
    assert "history" not in chat
    assert [(m["role"], m["content"], m["status"]) for m in chat["messages"]] == [
        ("user", "Hi\nthere", ReplyStatus.SUCCESS),
        ("assistant", "Hello", ReplyStatus.SUCCESS),
    ]
    assert chat["messages"][1]["steps"] == ["run_command ls"]

    assert chat_store.send_message(chat_id, "More")
    run_reply(chat_store.claim_reply(), agent, chat_store)
    messages, *settings = agent.calls[1]
    assert texts(messages) == [
        ("human", "Hi\nthere"),
        ("ai", "Hello"),
        ("human", "More"),
    ]
    repo, branch, get_model = settings
    assert (repo, branch) == ("owner/repo", "main")
    assert get_model() == "model-a"
    assert chat_store.claim_reply() is None


def test_agent_is_told_about_failed_replies(chat_store):
    chat_id = create(chat_store, "First")
    run_reply(chat_store.claim_reply(), FakeAgent(fail), chat_store)
    failed = last(chat_store, chat_id)
    assert (failed["status"], failed["content"]) == (ReplyStatus.FAILED, "LLM is down")

    chat_store.send_message(chat_id, "Second")
    agent = FakeAgent()
    run_reply(chat_store.claim_reply(), agent, chat_store)
    first, failure, second = texts(agent.calls[0][0])
    assert (first, second) == (("human", "First"), ("human", "Second"))
    assert failure[0] == "ai"
    assert "LLM is down" in failure[1]

    chat_store.send_message(chat_id, "Third")
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert len(agent.calls[1][0]) == 5


def test_chat_has_one_reply_at_a_time(chat_store):
    chat_id, other = create(chat_store), create(chat_store)
    with pytest.raises(ChatBusyError):
        chat_store.send_message(chat_id, "Too soon")
    reply = chat_store.claim_reply()
    assert reply.chat_id == chat_id
    with pytest.raises(ChatBusyError):
        chat_store.send_message(chat_id, "Too soon")
    assert len(chat_store.get_chat(chat_id)["messages"]) == 2

    run_reply(reply, FakeAgent(), chat_store)

    def send(i):
        try:
            return chat_store.send_message(chat_id, f"Message {i}")
        except ChatBusyError:
            return False

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(send, range(8))) == 1
    assert len(chat_store.get_chat(chat_id)["messages"]) == 4
    assert chat_store.claim_reply().chat_id == other


def test_chats_are_separate_and_listed_by_latest_activity(chat_store):
    first, second = create(chat_store, "One"), create(chat_store, "Two")
    agent = FakeAgent()
    run_reply(chat_store.claim_reply(), agent, chat_store)
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert texts(agent.calls[1][0]) == [("human", "Two")]
    assert [c["id"] for c in chat_store.list_chats(10)["items"]] == [second, first]
    chat_store.send_message(first, "Again")
    assert [c["id"] for c in chat_store.list_chats(10)["items"]] == [first, second]
    for offset, expected in [(0, [first]), (1, [second]), (2, [])]:
        page = chat_store.list_chats(1, offset)
        assert [c["id"] for c in page["items"]] == expected
        assert page["total"] == 2


def test_chats_can_be_searched_and_filtered(chat_store):
    def search(text="", has_repo=None):
        page = chat_store.list_chats(10, 0, text, has_repo)
        assert page["total"] == len(page["items"])
        return [chat["id"] for chat in page["items"]]

    plain = chat_store.create_chat(ChatRequest(message="Explain Docker"), "model-a")
    repo = chat_store.create_chat(
        ChatRequest(message="Fix the build", repo="acme/docker-app"), "model-a"
    )
    assert search() == [repo, plain]
    assert search("DOCKER") == [repo, plain]
    assert search("build") == [repo]
    assert search("%") == []
    assert search(has_repo=True) == [repo]
    assert search("docker", has_repo=False) == [plain]


def test_delete(chat_store):
    pending, running = create(chat_store, "One"), create(chat_store, "Two")
    assert chat_store.delete_chat(pending)
    reply = chat_store.claim_reply()
    assert reply.chat_id == running
    assert not chat_store.delete_chat(running)
    run_reply(reply, FakeAgent(), chat_store)
    assert chat_store.delete_chat(running)
    assert chat_store.get_chat(running) is None
    assert not chat_store.send_message(running, "Gone")
    assert chat_store.claim_reply() is None


def test_chat_thread_survives_database_errors():
    calls = []

    def claim_reply():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("database is locked")

    run_chats(
        FakeAgent(), SimpleNamespace(claim_reply=claim_reply), lambda: len(calls) == 2
    )
    assert len(calls) == 2


def test_worker_replies_during_a_task_and_finishes_replies_before_stopping(
    chat_store, tmp_path
):
    task_store = TaskStore(tmp_path / "test.db")
    run_store = RunStore(tmp_path / "test.db")
    interrupted = create(chat_store, "Interrupted")
    chat_store.claim_reply()
    during_task = create(chat_store, "During task")
    task_store.create_task(TaskRequest(instruction="Fix", repo="owner/repo"))
    replied, stop_sent = Event(), Event()
    discarded = []

    class WorkerAgent(FakeAgent):
        def start_task(self, *args, **kwargs):
            assert replied.wait(10)
            chat_store.send_message(during_task, "While stopping")
            assert stop_sent.wait(10)
            return "done"

    def reply():
        if not replied.is_set():
            replied.set()
            return "First"
        os.kill(os.getpid(), signal.SIGTERM)
        stop_sent.set()
        time.sleep(1)
        return "Second"

    # The message is sent after the first reply is saved
    original = chat_store.finish_reply
    saved = Event()

    def finish_reply(*args):
        original(*args)
        saved.set()

    chat_store.finish_reply = finish_reply
    wait = replied.wait
    replied.wait = lambda timeout: wait(timeout) and saved.wait(timeout)

    handlers = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        agent = WorkerAgent(reply)
        run_worker(
            tmp_path / "worker.lock",
            agent,
            run_store,
            chat_store,
            lambda run: do_run(run, agent, run_store),
            discarded.append,
        )
    finally:
        for sig, handler in handlers.items():
            signal.signal(sig, handler)

    assert last(chat_store, interrupted)["status"] == ReplyStatus.FAILED
    assert discarded == [interrupted]
    assert [m["content"] for m in chat_store.get_chat(during_task)["messages"]] == [
        "During task",
        "First",
        "While stopping",
        "Second",
    ]
    assert task_store.list_tasks(1)["items"][0]["status"] == TaskStatus.SUCCESS


class FakeModel(GenericFakeChatModel):
    seen: list = Field(default_factory=list)
    tools: list = Field(default_factory=list)

    def bind_tools(self, tools, **kwargs):
        self.tools.append({tool.name for tool in tools})
        return self

    def _generate(self, messages, *args, **kwargs):
        self.seen.append(messages)
        return super()._generate(messages, *args, **kwargs)


class Provider(WorkspaceSandboxProvider):
    def __init__(self, root, error=None):
        super().__init__(root)
        self.stopped = []
        self._error = error

    def create(self, id):
        if self._error:
            raise RuntimeError(self._error)
        super().create(id)

    def stop(self, id):
        self.stopped.append(id)


def tool_call(name, **args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": name}])


@pytest.fixture
def make_agent(monkeypatch):
    def make(provider, *replies):
        model = FakeModel(messages=iter(replies), seen=[], tools=[])
        monkeypatch.setattr(
            "loom_code.core.agent.agent.init_chat_model", lambda **kwargs: model
        )
        agent = Agent(
            get_llm_config=lambda: LLMConfig.model_validate(
                {"api_url": "http://localhost", "api_key": "x"}
            ),
            get_default_model=lambda: "model",
            context_window=32_768,
            git_helper=None,  # ty: ignore[invalid-argument-type]
            get_sandbox_provider=lambda: provider,
        )
        return agent, model

    return make


def test_real_agent_keeps_tool_results_and_files_between_replies(
    chat_store, make_agent, tmp_path
):
    provider = Provider(tmp_path / "sandbox")
    agent, model = make_agent(
        provider,
        tool_call("run_command", command="echo saved > file; echo output"),
        AIMessage("Saved"),
        AIMessage('"Saving a file"'),
        tool_call("run_command", command="cat file"),
        AIMessage("It's there"),
    )
    chat_id = create(chat_store, "Save a file")
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert last(chat_store, chat_id)["content"] == "Saved"
    assert last(chat_store, chat_id)["steps"] == [
        "run_command echo saved > file; echo output",
    ]
    assert chat_store.get_chat(chat_id)["title"] == "Saving a file"
    title_prompt, transcript = model.seen[2]
    assert title_prompt.text.startswith("You write titles for chats.")
    assert (
        transcript.text
        == "<user>\nSave a file\n</user>\n\n<assistant>\nSaved\n</assistant>"
    )

    chat_store.send_message(chat_id, "Is it there?")
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert last(chat_store, chat_id)["content"] == "It's there"
    assert provider.stopped == [chat_id, chat_id]
    assert len(model.seen) == 5

    # The second reply's first call has the first reply's tool output
    tool_outputs = [m.text for m in model.seen[3] if isinstance(m, ToolMessage)]
    assert "exit code: 0\noutput\n" in tool_outputs
    assert any(isinstance(m, ToolMessage) and "saved" in m.text for m in model.seen[-1])


def test_sandbox_is_only_stopped_if_the_agent_tried_to_create_it(
    chat_store, make_agent, tmp_path
):
    provider = Provider(tmp_path)
    agent, _ = make_agent(provider, AIMessage("Hello"))
    create(chat_store)
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert provider.stopped == []

    provider = Provider(tmp_path, error="VM failed to start")
    agent, _ = make_agent(provider, tool_call("run_command", command="ls"))
    chat_id = create(chat_store)
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert provider.stopped == [chat_id]
    assert last(chat_store, chat_id)["content"] == "VM failed to start"


def test_git_tools_and_instructions_need_a_repo(make_agent, tmp_path):
    for repo in (None, "owner/repo"):
        agent, model = make_agent(Provider(tmp_path), AIMessage("Hello"))
        agent.reply("id", [HumanMessage("Hi")], repo, "dev", "m", lambda step: None)
        has_git = {"run_github_command", "call_github_api"} <= model.tools[0]
        prompt = model.seen[0][0].text
        assert has_git == (repo is not None)
        assert ("git clone https://github.com/owner/repo.git" in prompt) == has_git
        assert ("base branch dev" in prompt) == has_git
        assert WorkspaceSandboxProvider.instructions in prompt
        assert "{" not in prompt


def test_chat_api(client, chat_store):
    body = {"message": " Hi ", "repo": "owner/repo", "base_branch": "dev"}
    response = client.post("/chats", json=body)
    assert response.status_code == 202
    chat_id = response.json()["id"]
    chat = client.get(f"/chats/{chat_id}").json()
    assert (chat["model"], chat["base_branch"]) == (DEFAULT_MODEL, "dev")
    assert chat["messages"][0]["content"] == "Hi"
    assert chat["messages"][1]["status"] == "pending"
    page = client.get("/chats").json()
    assert ([c["id"] for c in page["items"]], page["total"]) == ([chat_id], 1)
    assert client.get("/chats?offset=1").json() == {"items": [], "total": 1}
    assert client.get("/chats?offset=-1").status_code == 422

    url = f"/chats/{chat_id}/messages"
    assert client.post(url, json={"message": "More"}).status_code == 409
    reply = chat_store.claim_reply()
    assert client.delete(f"/chats/{chat_id}").status_code == 409
    run_reply(reply, FakeAgent(), chat_store)
    assert client.post(url, json={"message": " "}).status_code == 422
    assert client.post(url, json={"message": "More"}).status_code == 202
    assert client.delete(f"/chats/{chat_id}").status_code == 204

    assert client.get(f"/chats/{chat_id}").status_code == 404
    assert client.delete(f"/chats/{chat_id}").status_code == 404
    assert client.post(url, json={"message": "More"}).status_code == 404


@pytest.mark.parametrize("body", [{}, {"message": ""}, {"message": "Hi", "repo": "x"}])
def test_invalid_chats_are_rejected(client, body):
    assert client.post("/chats", json=body).status_code == 422


def test_repo_is_optional(client):
    chat_id = client.post("/chats", json={"message": "Hi"}).json()["id"]
    chat = client.get(f"/chats/{chat_id}").json()
    assert (chat["repo"], chat["base_branch"]) == (None, None)


def test_chat_model_can_be_updated(client):
    chat_id = client.post("/chats", json={"message": "Hi"}).json()["id"]
    response = client.patch(f"/chats/{chat_id}/model?model=model-b")
    assert response.status_code == 200
    assert response.json()["model"] == "model-b"
    assert client.patch("/chats/missing/model?model=model-b").status_code == 404


def test_pending_reply_can_be_cancelled(client, chat_store):
    chat_id = client.post("/chats", json={"message": "Hi"}).json()["id"]
    assert client.post(f"/chats/{chat_id}/cancel").status_code == 202
    chat = client.get(f"/chats/{chat_id}").json()
    assert chat["messages"][1]["status"] == "cancelled"
    # A new message can be sent after cancelling
    assert (
        client.post(f"/chats/{chat_id}/messages", json={"message": "Again"}).status_code
        == 202
    )


def test_running_reply_is_marked_cancelling(client, chat_store):
    chat_id = client.post("/chats", json={"message": "Hi"}).json()["id"]
    reply = chat_store.claim_reply()
    assert reply is not None
    assert client.post(f"/chats/{chat_id}/cancel").status_code == 202
    assert chat_store.is_reply_cancelling(reply.id)
    # It can't be deleted while it's still stopping
    assert client.delete(f"/chats/{chat_id}").status_code == 409


def test_cancelling_a_missing_chat_returns_404(client):
    assert client.post("/chats/missing/cancel").status_code == 404


def test_a_cancelling_reply_keeps_partial_work(chat_store):
    chat_id = create(chat_store, "Hi")
    reply = chat_store.claim_reply()
    assert chat_store.cancel_reply(chat_id)
    assert chat_store.is_reply_cancelling(reply.id)
    run_reply(reply, FakeAgent(lambda: "Partial answer"), chat_store)
    last_msg = chat_store.get_chat(chat_id)["messages"][-1]
    assert (last_msg["status"], last_msg["content"]) == ("cancelled", "Partial answer")


def test_a_reply_stopped_before_the_model_answered_has_no_content(chat_store):
    class StoppedAgent(FakeAgent):
        def reply(self, chat_id, messages, *args, **kwargs):
            return messages

    chat_id = create(chat_store, "Take your time")
    reply = chat_store.claim_reply()
    assert chat_store.cancel_reply(chat_id)
    run_reply(reply, StoppedAgent(), chat_store)
    last_msg = chat_store.get_chat(chat_id)["messages"][-1]
    assert (last_msg["role"], last_msg["status"], last_msg["content"]) == (
        "assistant",
        "cancelled",
        "",
    )


def test_chat_can_be_renamed(client):
    chat_id = client.post("/chats", json={"message": "Hi"}).json()["id"]
    url = f"/chats/{chat_id}/title"
    response = client.patch(url, json={"title": "  Plan the release  "})
    assert response.status_code == 200
    assert response.json()["title"] == "Plan the release"
    assert client.get("/chats").json()["items"][0]["title"] == "Plan the release"
    assert client.patch(url, json={"title": "x" * 80}).status_code == 200
    for body in ({"title": "   "}, {"title": ""}, {"title": "x" * 81}, {}):
        assert client.patch(url, json=body).status_code == 422
    assert client.get(f"/chats/{chat_id}").json()["title"] == "x" * 80
    assert (
        client.patch("/chats/missing/title", json={"title": "New"}).status_code == 404
    )


def test_title_is_written_after_the_first_successful_reply(chat_store):
    chat_id = create(chat_store, "Fix the login bug\nIt fails on Safari")
    run_reply(chat_store.claim_reply(), FakeAgent(fail), chat_store)
    assert chat_store.get_chat(chat_id)["title"] == "Fix the login bug"

    titles = iter(['Title: "Safari login fix"\nMore text', "Second title"])
    agent = FakeAgent(title=lambda: next(titles))
    chat_store.send_message(chat_id, "Try again")
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert chat_store.get_chat(chat_id)["title"] == "Safari login fix"
    assert agent.title_calls == [
        ("Fix the login bug\nIt fails on Safari", "Hello", "model-a")
    ]

    chat_store.send_message(chat_id, "Thanks")
    run_reply(chat_store.claim_reply(), agent, chat_store)
    assert chat_store.get_chat(chat_id)["title"] == "Safari login fix"
    assert len(agent.title_calls) == 1


def test_titles_are_capped(chat_store):
    chat_id = create(chat_store, "Hi")
    run_reply(chat_store.claim_reply(), FakeAgent(title=lambda: "y" * 100), chat_store)
    assert chat_store.get_chat(chat_id)["title"] == "y" * 80


def test_renaming_wins_over_the_written_title(client, chat_store):
    chat_id = create(chat_store, "Hi")
    reply = chat_store.claim_reply()
    assert (
        client.patch(f"/chats/{chat_id}/title", json={"title": "Mine"}).status_code
        == 200
    )
    agent = FakeAgent(title=lambda: "Greeting the agent")
    run_reply(reply, agent, chat_store)
    assert len(agent.title_calls) == 1
    assert chat_store.get_chat(chat_id)["title"] == "Mine"


def test_title_failures_are_ignored(chat_store, caplog):
    def broken_title():
        raise RuntimeError("title model is down")

    chat_id = create(chat_store, "Hi")
    run_reply(chat_store.claim_reply(), FakeAgent(title=broken_title), chat_store)
    chat = chat_store.get_chat(chat_id)
    assert chat["title"] == "Hi"
    assert (chat["messages"][1]["status"], chat["messages"][1]["content"]) == (
        ReplyStatus.SUCCESS,
        "Hello",
    )
    assert (
        f"Couldn't write a title for chat {chat_id}: title model is down" in caplog.text
    )
    assert chat_store.claim_reply() is None
