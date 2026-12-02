import shlex
import subprocess

import requests
from langchain.chat_models import BaseChatModel
from langchain.tools import BaseTool, ToolRuntime, tool

from .calculator import calculator
from .context import AgentContext
from .web_browser import create_web_browser


def _format(result: subprocess.CompletedProcess) -> str:
    return f"exit code: {result.returncode}\n{result.stdout}{result.stderr}"


@tool
def create_sandbox(runtime: ToolRuntime[AgentContext]) -> str:
    """Create the sandbox where the repository is cloned and all commands run."""
    # Set first, so a sandbox that fails to start is still cleaned up
    runtime.context.sandbox_created = True
    runtime.context.sandbox_provider.create(runtime.context.task_id)
    return "Sandbox created"


@tool
def run_github_command(
    runtime: ToolRuntime[AgentContext],
    command: str,
    require_creds: bool = False,
    repo: str | None = None,
) -> str:
    """Run a git command in the sandbox. If this command requires credentials for the git host (e.g. clone, fetch, push), set require_creds to True. With several repositories, set repo to the one the command is for."""
    args = shlex.split(command)

    if require_creds and args and args[0] == "git":
        args = runtime.context.git_helper.auth_command(
            repo or runtime.context.repo, args
        )

    return _format(
        runtime.context.sandbox_provider.run_command(
            runtime.context.task_id, shlex.join(args)
        )
    )


@tool
def call_github_api(
    runtime: ToolRuntime[AgentContext],
    method: str,
    url: str,
    payload: dict | None = None,
    repo: str | None = None,
) -> dict:
    """Call the git host's REST API (base URL given in the instructions) and return the JSON response. With several repositories, set repo to the one the call is for."""
    try:
        return runtime.context.git_helper.request(
            repo or runtime.context.repo, method, url, payload
        )
    except requests.HTTPError as e:
        return {"error": str(e), "response": e.response.text}


@tool
def run_command(runtime: ToolRuntime[AgentContext], command: str) -> str:
    """Run a shell command in the sandbox and return its exit code and output."""
    return _format(
        runtime.context.sandbox_provider.run_command(runtime.context.task_id, command)
    )


def create_tools(
    model: BaseChatModel, context_window: int, has_repo: bool = True
) -> list[BaseTool]:
    return [
        create_sandbox,
        *([run_github_command, call_github_api] if has_repo else []),
        run_command,
        calculator,
        # A quarter of the window at 2 chars/token, like ToolOutputLimitMiddleware
        create_web_browser(model, max_chars=context_window // 2),
    ]


__all__ = ["create_tools"]
