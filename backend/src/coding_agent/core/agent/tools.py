import shlex
import subprocess

from langchain.tools import ToolRuntime, tool

from .context import AgentContext


def _format(result: subprocess.CompletedProcess) -> str:
    return f"exit code: {result.returncode}\n{result.stdout}{result.stderr}"


@tool
def create_sandbox(runtime: ToolRuntime[AgentContext]) -> str:
    """Create the sandbox VM where the repository is cloned and all commands run."""
    runtime.context.sandbox_provider.create(runtime.context.task_id)
    return "Sandbox created"


@tool
def run_github_command(
    runtime: ToolRuntime[AgentContext], command: str, require_creds: bool = False
) -> str:
    """Run a git command in the sandbox. If this command require GitHub credentials, e.g. `git clone https://github.com/owner/repo.git .`, set require_creds to True"""
    args = shlex.split(command)

    if require_creds and args and args[0] == "git":
        args = runtime.context.git_helper.auth_command(runtime.context.repo, args)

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
) -> dict:
    """Call the GitHub REST API (https://api.github.com/...) and return the JSON response."""
    return runtime.context.git_helper.request(
        runtime.context.repo, method, url, payload
    )


@tool
def run_command(runtime: ToolRuntime[AgentContext], command: str) -> str:
    """Run a shell command in the sandbox and return its exit code and output."""
    return _format(
        runtime.context.sandbox_provider.run_command(runtime.context.task_id, command)
    )


def create_tools():
    return [create_sandbox, run_github_command, call_github_api, run_command]


__all__ = ["create_tools"]
