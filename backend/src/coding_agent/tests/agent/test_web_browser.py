from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from types import SimpleNamespace

import pytest

from coding_agent.core.agent import web_browser as module
from coding_agent.core.agent.page_text import select_text
from coding_agent.core.agent.tools import create_tools
from coding_agent.core.agent.web_browser import create_web_browser
from coding_agent.core.sandbox.workspace import WorkspaceSandboxProvider

HTML = b"""<html><head><style>hidden-style</style></head><body>
<script>hidden-script</script><h1>Title</h1><p>First</p><p>Second<br>line</p>
<pre><span>x</span> <span>=</span> <span>1</span>
    y = 2</pre><a href="../docs?a=1,2">Docs</a> caf\xc3\xa9
<a href="http://[bad">Broken</a></body></html>"""


class FakeModel:
    def __init__(self):
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return SimpleNamespace(text="answer")


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.paths.append(self.path)
            status, headers, body = self.server.pages.get(self.path, (404, {}, b""))
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.pages, server.paths = {}, []
    server.url = f"http://127.0.0.1:{server.server_port}"
    Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def model():
    return FakeModel()


@pytest.fixture
def browse(model, tmp_path):
    provider = WorkspaceSandboxProvider(tmp_path)
    provider.create("task")
    context = SimpleNamespace(sandbox_provider=provider, task_id="task")

    def run(url, question="", max_chars=10_000):
        browser = create_web_browser(model, max_chars)
        return browser.func(SimpleNamespace(context=context), url, question)

    return run


def html(body=HTML, status=200, **headers):
    return status, {"Content-Type": "text/html; charset=utf-8"} | headers, body


def test_reads_html_and_follows_redirects(server, browse, model, tmp_path):
    server.pages["/old"] = (302, {"Location": "/guide/page?q=a,b"}, b"")
    server.pages["/guide/page?q=a,b"] = html()

    assert browse(f"{server.url}/old", "What is x?") == "answer"
    prompt = model.prompts[0]
    assert "Answer this question: What is x?" in prompt
    assert f'<page url="{server.url}/guide/page?q=a,b">' in prompt
    assert f"[Docs]({server.url}/docs?a=1,2) café" in prompt
    assert "x = 1\n    y = 2" in prompt
    assert "First\n\nSecond\nline" in prompt
    assert "hidden" not in prompt
    assert list((tmp_path / "task").iterdir()) == []


def test_summarizes_without_a_question(server, browse, model):
    server.pages["/data"] = (200, {"Content-Type": "application/json"}, b'{"a": 1}')
    assert browse(f"{server.url}/data") == "answer"
    assert "Summarize the page." in model.prompts[0]
    assert '{"a": 1}' in model.prompts[0]


@pytest.mark.parametrize(
    ("page", "error"),
    [
        ((404, {}, b""), "404"),
        ((200, {"Content-Type": "image/png"}, b"\x89PNG\xff"), "image/png"),
        ((200, {}, b"text"), "none"),
        (html(b"<script>app()</script>"), "JavaScript"),
        ((302, {"Location": "file:///etc/passwd"}, b""), "rotocol"),
    ],
)
def test_page_errors_are_returned(server, browse, model, page, error):
    server.pages["/page"] = page
    result = browse(f"{server.url}/page")
    assert result.startswith("Error: ")
    assert error in result
    assert not model.prompts


@pytest.mark.parametrize(
    "url", ["", "example.com", "file:///etc/passwd", "http://", "-o/tmp/x", "http://[x"]
)
def test_invalid_urls_are_rejected(browse, model, url):
    assert browse(url).startswith("Error: ")
    assert not model.prompts


def test_url_cannot_run_shell_commands_or_expand(server, browse, tmp_path):
    browse(f"{server.url}/$(touch injected)';touch injected;'")
    browse(f"{server.url}/{{a,b}}")
    assert not (tmp_path / "task" / "injected").exists()
    assert len(server.paths) <= 2


def test_needs_the_sandbox(model, tmp_path):
    context = SimpleNamespace(
        sandbox_provider=WorkspaceSandboxProvider(tmp_path), task_id="missing"
    )
    browser = create_web_browser(model, 1000)
    result = browser.func(SimpleNamespace(context=context), "http://example.com")
    assert result == "Error: Create the sandbox first"


def test_large_pages_are_cut(server, browse, model, monkeypatch):
    monkeypatch.setattr(module, "MAX_PAGE_BYTES", 100)
    # No Content-Length, so curl can't reject it up front
    server.pages["/big"] = (200, {"Content-Type": "text/plain"}, b"a" * 5000)
    result = browse(f"{server.url}/big")
    assert result.startswith("Error: ") or "a" * 101 not in model.prompts[0]


def test_output_from_login_scripts_is_ignored(
    server, browse, model, monkeypatch, tmp_path
):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".bash_profile").write_text("echo welcome\n")
    monkeypatch.setenv("HOME", str(home))
    server.pages["/page"] = html()
    assert browse(f"{server.url}/page") == "answer"
    assert "welcome" not in model.prompts[0]


def test_long_pages_keep_the_most_relevant_parts():
    text = "intro " * 2000 + "The timeout option is 30 seconds. " + "outro " * 2000
    selected = select_text(text, "What is the timeout option?", 4000)
    assert "timeout option is 30" in selected
    assert len(selected) <= 4000
    assert select_text(text, "", 4000).startswith("intro")
    assert select_text("short", "question", 4000) == "short"
    assert len(select_text(text, "timeout", 500)) == 500


def test_agent_has_the_tools(model):
    names = {tool.name for tool in create_tools(model, 32_768)}
    assert {"calculator", "web_browser"} <= names
    browser = next(t for t in create_tools(model, 1000) if t.name == "web_browser")
    # What the model sees: no runtime argument
    assert set(browser.tool_call_schema.model_json_schema()["properties"]) == {
        "url",
        "question",
    }
