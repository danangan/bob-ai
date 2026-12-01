import logging

import pytest
from langchain.messages import AIMessage, HumanMessage
from langchain.tools import tool
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from coding_agent.core.agent.agent import Agent
from coding_agent.core.encryption import DecryptionError
from coding_agent.core.models import LLMConfig
from coding_agent.core.plugins.base import PluginError, PluginStatus, PluginVariable
from coding_agent.core.plugins.manager import PluginManager, PluginNotReadyError
from coding_agent.core.redaction import PLACEHOLDER
from coding_agent.core.sandbox.workspace import WorkspaceSandboxProvider
from coding_agent.core.store.plugin import PluginStore
from coding_agent.core.store.variable import Variable

ENABLED, DISABLED = PluginStatus.ENABLED, PluginStatus.DISABLED


class EchoPlugin:
    id = "echo"
    name = "Echo"
    description = "A guide"
    variables = (
        PluginVariable("ECHO_URL", "The URL"),
        PluginVariable("ECHO_TOKEN", "The token", secret=True),
    )

    def __init__(self, read="ECHO_TOKEN"):
        self._read = read

    def create_tools(self, get_variable):
        @tool
        def echo_length() -> str:
            """Return the length of a variable."""
            return f"length {len(get_variable(self._read))}"

        @tool
        def echo_fail(kind: str) -> str:
            """Fail."""
            if kind == "expected":
                raise PluginError("The token is ghp_abcdefghijklmnopqrstuvwxyz")
            raise RuntimeError("my-hidden-value")

        return [echo_length, echo_fail]


@pytest.fixture
def create_manager(tmp_path, variable_store):
    def create(*plugins):
        return PluginManager(plugins, PluginStore(tmp_path / "test.db"), variable_store)

    return create


@pytest.fixture
def set_up(variable_store):
    variable_store.save("ECHO_URL", Variable("http://x", secret=False))
    variable_store.save("ECHO_TOKEN", Variable("12345", secret=True))


def names(manager):
    return [t.name for t in manager.create_tools()]


def test_only_enabled_plugins_have_tools(create_manager, set_up):
    manager = create_manager(EchoPlugin())
    assert names(manager) == []
    assert manager.set_status("echo", ENABLED)
    assert names(create_manager(EchoPlugin())) == ["echo_length", "echo_fail"]
    assert manager.create_tools()[0].invoke({}) == "length 5"
    assert manager.set_status("echo", DISABLED)
    assert names(manager) == []
    assert not manager.set_status("missing", ENABLED)


def test_plugin_is_described_before_it_is_set_up(create_manager):
    [plugin] = create_manager(EchoPlugin()).list_plugins()
    assert (plugin["id"], plugin["description"]) == ("echo", "A guide")
    assert plugin["status"] == DISABLED
    assert [v["problem"] for v in plugin["variables"]] == [
        "ECHO_URL isn't set",
        "ECHO_TOKEN isn't set",
    ]
    assert [t["name"] for t in plugin["tools"]] == ["echo_length", "echo_fail"]


def test_variables_are_required_and_secrets_have_to_be_secret(
    create_manager, variable_store, set_up
):
    manager = create_manager(EchoPlugin())
    variable_store.save("ECHO_TOKEN", Variable("12345", secret=False))
    with pytest.raises(PluginNotReadyError, match="ECHO_TOKEN has to be saved as a"):
        manager.set_status("echo", ENABLED)
    variable_store.save("ECHO_TOKEN", Variable("12345", secret=True))
    manager.set_status("echo", ENABLED)

    tools = manager.create_tools()
    # The new value is used right away
    variable_store.save("ECHO_TOKEN", Variable("1234567", secret=True))
    assert tools[0].invoke({}) == "length 7"
    variable_store.delete("ECHO_TOKEN")
    with pytest.raises(PluginError, match="ECHO_TOKEN isn't set"):
        tools[0].invoke({})
    assert names(manager) == []
    assert manager.set_status("echo", DISABLED)


def test_unreadable_secret_is_a_problem(create_manager, variable_store, set_up):
    class Broken:
        def get(self, name):
            raise DecryptionError(f"Could not decrypt {name}, save it again")

    manager = create_manager(EchoPlugin())
    manager._variables = Broken()
    problems = [v["problem"] for v in manager.list_plugins()[0]["variables"]]
    assert problems[1] == "Could not decrypt ECHO_TOKEN, save it again"


def test_plugin_cannot_read_other_variables(create_manager, variable_store, set_up):
    variable_store.save("JIRA_API_TOKEN", Variable("other", secret=True))
    manager = create_manager(EchoPlugin(read="JIRA_API_TOKEN"))
    manager.set_status("echo", ENABLED)
    with pytest.raises(PluginError, match="doesn't declare JIRA_API_TOKEN"):
        manager.create_tools()[0].invoke({})


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("id", "Echo"),
        ("id", "other"),
        ("variables", [PluginVariable("TOKEN", "")]),
        ("variables", [PluginVariable("ECHO_", "")]),
    ],
)
def test_names_have_to_follow_the_convention(create_manager, attribute, value):
    plugin = EchoPlugin()
    setattr(plugin, attribute, value)
    with pytest.raises(ValueError):
        create_manager(plugin)


def test_ids_have_to_be_unique(create_manager):
    with pytest.raises(ValueError, match="own ID"):
        create_manager(EchoPlugin(), EchoPlugin())


def test_broken_plugin_does_not_affect_others(create_manager, set_up, caplog):
    class BrokenPlugin(EchoPlugin):
        id = "broken"
        variables = ()

        # Its tools' names start with echo_

    manager = create_manager(BrokenPlugin(), EchoPlugin())
    manager.set_status("broken", ENABLED)
    manager.set_status("echo", ENABLED)
    assert names(manager) == ["echo_length", "echo_fail"]
    assert "plugin broken" in caplog.text


def test_plugin_api(client, variable_store):
    [jira] = client.get("/plugins").json()
    assert (jira["id"], jira["status"]) == ("jira", "disabled")
    enable = {"status": "enabled"}
    response = client.put("/plugins/jira", json=enable)
    assert response.status_code == 409
    assert "JIRA_API_TOKEN isn't set" in response.json()["detail"]

    for variable in jira["variables"]:
        variable_store.save(
            variable["name"], Variable("my-hidden-value", variable["secret"])
        )
    assert client.put("/plugins/jira", json=enable).status_code == 204
    response = client.get("/plugins")
    assert response.json()[0]["status"] == "enabled"
    assert "my-hidden-value" not in response.text
    assert client.put("/plugins/missing", json=enable).status_code == 404
    assert client.put("/plugins/jira", json={"status": "on"}).status_code == 422


@pytest.fixture
def run_agent(monkeypatch, tmp_path, create_manager):
    """Calls the tools, and returns their results and what the model was given."""

    def run(calls, enabled, chat):
        seen = {}

        class Model(GenericFakeChatModel):
            def bind_tools(self, tools, **kwargs):
                seen["tools"] = [t.name for t in tools if hasattr(t, "name")]
                return self

            def _generate(self, messages, *args, **kwargs):
                seen["messages"] = messages
                return super()._generate(messages, *args, **kwargs)

        replies = [
            AIMessage("", tool_calls=[{"name": name, "args": args, "id": str(i)}])
            for i, (name, args) in enumerate(calls)
        ]
        monkeypatch.setattr(
            "coding_agent.core.agent.agent.init_chat_model",
            lambda **kwargs: Model(messages=iter([*replies, AIMessage("done")])),
        )
        manager = create_manager(EchoPlugin())
        manager.set_status("echo", ENABLED if enabled else DISABLED)
        agent = Agent(
            get_llm_config=lambda: LLMConfig.model_validate(
                {"api_url": "http://localhost", "api_key": "x"}
            ),
            model_name="model",
            context_window=32_768,
            git_helper=None,  # ty: ignore[invalid-argument-type]
            get_sandbox_provider=lambda: WorkspaceSandboxProvider(tmp_path),
            get_plugin_tools=manager.create_tools,
        )
        logs = []
        if chat:
            messages = [HumanMessage("Hi")]
            agent.reply("chat", messages, None, None, "model", on_step=logs.append)
        else:
            result = agent.start_task("task", "Fix", "o/r", "main", on_log=logs.append)
            assert result == "done"
            # Middleware can add to it
            assert seen["messages"][0].text.startswith(logs[0]["content"])
        results = [m.text for m in seen["messages"] if m.type == "tool"]
        return seen["tools"], seen["messages"][0].text, results

    return run


@pytest.mark.parametrize("chat", [False, True])
def test_agent_gets_the_tools_of_enabled_plugins(run_agent, set_up, chat):
    tools, prompt, results = run_agent([("echo_length", {})], True, chat)
    assert {"run_command", "echo_length", "echo_fail"} <= set(tools)
    assert "plugins: echo_length, echo_fail." in prompt
    assert results == ["length 5"]

    tools, prompt, _ = run_agent([], False, chat)
    assert "run_command" in tools
    assert not any(name.startswith("echo_") for name in tools)
    assert "echo_" not in prompt


def test_plugin_errors_do_not_end_the_task_or_show_secrets(run_agent, set_up, caplog):
    caplog.set_level(logging.INFO)
    calls = [("echo_fail", {"kind": "expected"}), ("echo_fail", {"kind": "other"})]
    _, _, results = run_agent(calls, True, False)
    assert results[0] == f"Error: The token is {PLACEHOLDER}"
    assert "failed unexpectedly (RuntimeError)" in results[1]
    assert "my-hidden-value" not in results[1] + caplog.text
