import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from coding_agent.core.agent.agent import Agent
from coding_agent.core.llm import (
    LLMClient,
    LLMUnavailableError,
    resolve_default_model,
)
from coding_agent.tests.conftest import DEFAULT_MODEL

TASK = {"instruction": "Fix the bug", "repo": "owner/repo"}


@pytest.fixture
def upstream():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.request = (self.path, self.headers)
            self.send_response(self.server.status)
            self.send_header("Content-Type", self.server.content_type)
            self.end_headers()
            self.wfile.write(self.server.body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.status = 200
    server.content_type = "application/json"
    server.body = json.dumps({"data": [{"id": "model-a"}, {"id": "model-b"}]}).encode()
    Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def test_list_models(client):
    response = client.get("/models")
    assert response.status_code == 200
    assert response.json() == {
        "default": DEFAULT_MODEL,
        "models": ["model-a", "model-b", DEFAULT_MODEL],
        "error": None,
    }


@pytest.mark.parametrize(
    ("models", "expected"),
    [
        (["a", "org/model:Q4", "org/model"], "org/model"),
        (["a", "org/model:Q4", "org/model:Q8"], "org/model:Q4"),
        (["a", "Org/Model:Q4"], "Org/Model:Q4"),
        (["a", "b"], "a"),
        ([], "org/model"),
    ],
)
def test_resolve_default_model(models, expected):
    assert resolve_default_model("org/model", models) == expected


def test_listed_default_is_the_one_tasks_use(client, llm_client, queue):
    llm_client.models = ("model-a", f"{DEFAULT_MODEL}:Q4_K_M")
    default = client.get("/models").json()["default"]
    assert default == f"{DEFAULT_MODEL}:Q4_K_M"

    client.post("/tasks", json=TASK)
    assert queue.jobs[0]["task"]["model"] == default


def test_task_uses_configured_model_when_upstream_is_down(client, llm_client, queue):
    llm_client.error = "Connection error."
    assert client.post("/tasks", json=TASK).status_code == 202
    assert queue.jobs[0]["task"]["model"] == DEFAULT_MODEL


def test_list_models_reports_upstream_failure(client, llm_client):
    llm_client.error = "Connection error."
    response = client.get("/models")
    assert response.status_code == 200
    assert response.json() == {
        "default": DEFAULT_MODEL,
        "models": [],
        "error": "Could not list models: Connection error.",
    }


@pytest.mark.parametrize(
    ("body", "expected"), [({"model": "model-b"}, "model-b"), ({}, DEFAULT_MODEL)]
)
def test_task_model_is_stored_and_queued(client, queue, task_store, body, expected):
    assert client.post("/tasks", json=TASK | body).status_code == 202
    assert task_store.tasks[0].model == expected
    assert queue.jobs[0]["task"]["model"] == expected


@pytest.mark.parametrize(
    ("provider", "base_path", "path"),
    [
        ("openai", "", "/models"),
        ("openai", "/v1", "/v1/models"),
        ("anthropic", "", "/v1/models"),
    ],
)
def test_llm_client_lists_upstream_models(upstream, provider, base_path, path):
    url = f" http://127.0.0.1:{upstream.server_port}{base_path}"
    llm = LLMClient(provider, url, "secret")
    assert llm.list_models() == ["model-a", "model-b"]

    request_path, headers = upstream.request
    assert request_path.split("?")[0] == path
    assert headers["Authorization"] == "Bearer secret"


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
def test_llm_client_wraps_upstream_errors(upstream, provider):
    upstream.status = 500
    llm = LLMClient(provider, f"http://127.0.0.1:{upstream.server_port}", "secret")
    with pytest.raises(LLMUnavailableError):
        llm.list_models()


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
@pytest.mark.parametrize("content_type", ["text/html", "application/json"])
def test_llm_client_wraps_unexpected_bodies(upstream, provider, content_type):
    upstream.content_type = content_type
    upstream.body = b"<html></html>"
    llm = LLMClient(provider, f"http://127.0.0.1:{upstream.server_port}", "secret")
    with pytest.raises(LLMUnavailableError, match="LLM_BASE_URL"):
        llm.list_models()


@pytest.mark.parametrize(
    ("args", "expected"), [(("model-b",), "model-b"), ((), DEFAULT_MODEL)]
)
def test_agent_uses_the_task_model(monkeypatch, args, expected):
    used = []

    class StopEarly(Exception):
        pass

    def fake_init_chat_model(**kwargs):
        used.append(kwargs["model"])
        raise StopEarly

    monkeypatch.setattr(
        "coding_agent.core.agent.agent.init_chat_model", fake_init_chat_model
    )
    agent = Agent(
        provider="openai",
        model_name=DEFAULT_MODEL,
        llm_api_url="http://localhost",
        llm_api_key="secret",
        max_model_calls=1,
        context_window=32_768,
        git_helper=None,  # ty: ignore[invalid-argument-type]
        sandbox_provider=None,  # ty: ignore[invalid-argument-type]
    )
    with pytest.raises(StopEarly):
        agent.start_task("id", "Fix the bug", "owner/repo", "main", *args)
    assert used == [expected]
