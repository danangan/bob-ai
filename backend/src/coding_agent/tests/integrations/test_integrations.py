import logging

import pytest
from langchain.messages import AIMessage, HumanMessage
from langchain.tools import tool
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from coding_agent.core.agent.agent import Agent
from coding_agent.core.integrations.base import (
    IntegrationError,
    IntegrationStatus,
    IntegrationVariable,
)
from coding_agent.core.integrations.manager import (
    IntegrationManager,
    IntegrationNotReadyError,
)
from coding_agent.core.integrations.store import IntegrationStore
from coding_agent.core.sandbox.workspace import WorkspaceSandboxProvider
from coding_agent.core.security.encryption import DecryptionError
from coding_agent.core.security.redaction import PLACEHOLDER
from coding_agent.core.settings.models import LLMConfig
from coding_agent.core.variables.store import Variable

ENABLED, DISABLED = IntegrationStatus.ENABLED, IntegrationStatus.DISABLED


class EchoIntegration:
    id = "echo"
    name = "Echo"
    description = "A guide"
    variables = (
        IntegrationVariable("ECHO_URL", "The URL"),
        IntegrationVariable("ECHO_TOKEN", "The token", secret=True),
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
                raise IntegrationError("The token is ghp_abcdefghijklmnopqrstuvwxyz")
            raise RuntimeError("my-hidden-value")

        return [echo_length, echo_fail]


@pytest.fixture
def create_manager(tmp_path, variable_store):
    def create(*integrations):
        return IntegrationManager(
            integrations, IntegrationStore(tmp_path / "test.db"), variable_store
        )

    return create


@pytest.fixture
def set_up(variable_store):
    variable_store.save("ECHO_URL", Variable("http://x", secret=False))
    variable_store.save("ECHO_TOKEN", Variable("12345", secret=True))


def names(manager):
    return [t.name for t in manager.create_tools()]


def test_only_enabled_integrations_have_tools(create_manager, set_up):
    manager = create_manager(EchoIntegration())
    assert names(manager) == []
    assert manager.set_status("echo", ENABLED)
    assert names(create_manager(EchoIntegration())) == ["echo_length", "echo_fail"]
    assert manager.create_tools()[0].invoke({}) == "length 5"
    assert manager.set_status("echo", DISABLED)
    assert names(manager) == []
    assert not manager.set_status("missing", ENABLED)


def test_integration_is_described_before_it_is_set_up(create_manager):
    [integration] = create_manager(EchoIntegration()).list_integrations()
    assert (integration["id"], integration["description"]) == ("echo", "A guide")
    assert integration["status"] == DISABLED
    assert [v["problem"] for v in integration["variables"]] == [
        "ECHO_URL isn't set",
        "ECHO_TOKEN isn't set",
    ]
    assert [t["name"] for t in integration["tools"]] == ["echo_length", "echo_fail"]


def test_variables_are_required_and_secrets_have_to_be_secret(
    create_manager, variable_store, set_up
):
    manager = create_manager(EchoIntegration())
    variable_store.save("ECHO_TOKEN", Variable("12345", secret=False))
    with pytest.raises(
        IntegrationNotReadyError, match="ECHO_TOKEN has to be saved as a"
    ):
        manager.set_status("echo", ENABLED)
    variable_store.save("ECHO_TOKEN", Variable("12345", secret=True))
    manager.set_status("echo", ENABLED)

    tools = manager.create_tools()
    # The new value is used right away
    variable_store.save("ECHO_TOKEN", Variable("1234567", secret=True))
    assert tools[0].invoke({}) == "length 7"
    variable_store.delete("ECHO_TOKEN")
    with pytest.raises(IntegrationError, match="ECHO_TOKEN isn't set"):
        tools[0].invoke({})
    assert names(manager) == []
    assert manager.set_status("echo", DISABLED)


def test_unreadable_secret_is_a_problem(create_manager, variable_store, set_up):
    class Broken:
        def get(self, name):
            raise DecryptionError(f"Could not decrypt {name}, save it again")

    manager = create_manager(EchoIntegration())
    manager._variables = Broken()
    problems = [v["problem"] for v in manager.list_integrations()[0]["variables"]]
    assert problems[1] == "Could not decrypt ECHO_TOKEN, save it again"


def test_integration_cannot_read_other_variables(
    create_manager, variable_store, set_up
):
    variable_store.save("JIRA_API_TOKEN", Variable("other", secret=True))
    manager = create_manager(EchoIntegration(read="JIRA_API_TOKEN"))
    manager.set_status("echo", ENABLED)
    with pytest.raises(IntegrationError, match="doesn't declare JIRA_API_TOKEN"):
        manager.create_tools()[0].invoke({})


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("id", "Echo"),
        ("id", "other"),
        ("variables", [IntegrationVariable("TOKEN", "")]),
        ("variables", [IntegrationVariable("ECHO_", "")]),
    ],
)
def test_names_have_to_follow_the_convention(create_manager, attribute, value):
    integration = EchoIntegration()
    setattr(integration, attribute, value)
    with pytest.raises(ValueError):
        create_manager(integration)


def test_ids_have_to_be_unique(create_manager):
    with pytest.raises(ValueError, match="own ID"):
        create_manager(EchoIntegration(), EchoIntegration())


def test_broken_integration_does_not_affect_others(create_manager, set_up, caplog):
    class BrokenIntegration(EchoIntegration):
        id = "broken"
        variables = ()

        # Its tools' names start with echo_

    manager = create_manager(BrokenIntegration(), EchoIntegration())
    manager.set_status("broken", ENABLED)
    manager.set_status("echo", ENABLED)
    assert names(manager) == ["echo_length", "echo_fail"]
    assert "integration broken" in caplog.text


def test_integration_api(client, variable_store):
    [jira] = client.get("/integrations").json()
    assert (jira["id"], jira["status"]) == ("jira", "disabled")
    enable = {"status": "enabled"}
    response = client.put("/integrations/jira", json=enable)
    assert response.status_code == 409
    assert "JIRA_API_TOKEN isn't set" in response.json()["detail"]

    for variable in jira["variables"]:
        variable_store.save(
            variable["name"], Variable("my-hidden-value", variable["secret"])
        )
    assert client.put("/integrations/jira", json=enable).status_code == 204
    response = client.get("/integrations")
    assert response.json()[0]["status"] == "enabled"
    assert "my-hidden-value" not in response.text
    assert client.put("/integrations/missing", json=enable).status_code == 404
    assert client.put("/integrations/jira", json={"status": "on"}).status_code == 422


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
        manager = create_manager(EchoIntegration())
        manager.set_status("echo", ENABLED if enabled else DISABLED)
        agent = Agent(
            get_llm_config=lambda: LLMConfig.model_validate(
                {"api_url": "http://localhost", "api_key": "x"}
            ),
            model_name="model",
            context_window=32_768,
            git_helper=None,  # ty: ignore[invalid-argument-type]
            get_sandbox_provider=lambda: WorkspaceSandboxProvider(tmp_path),
            get_integration_tools=manager.create_tools,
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
def test_agent_gets_the_tools_of_enabled_integrations(run_agent, set_up, chat):
    tools, prompt, results = run_agent([("echo_length", {})], True, chat)
    assert {"run_command", "echo_length", "echo_fail"} <= set(tools)
    assert "integrations: echo_length, echo_fail." in prompt
    assert results == ["length 5"]

    tools, prompt, _ = run_agent([], False, chat)
    assert "run_command" in tools
    assert not any(name.startswith("echo_") for name in tools)
    assert "echo_" not in prompt


def test_integration_errors_do_not_end_the_task_or_show_secrets(
    run_agent, set_up, caplog
):
    caplog.set_level(logging.INFO)
    calls = [("echo_fail", {"kind": "expected"}), ("echo_fail", {"kind": "other"})]
    _, _, results = run_agent(calls, True, False)
    assert results[0] == f"Error: The token is {PLACEHOLDER}"
    assert "failed unexpectedly (RuntimeError)" in results[1]
    assert "my-hidden-value" not in results[1] + caplog.text
