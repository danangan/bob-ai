import subprocess
from dataclasses import dataclass, field
from threading import Lock
from typing import Protocol, runtime_checkable


@runtime_checkable
class SandboxProviderProtocol(Protocol):
    instructions: str
    """Added to the system prompt."""

    def create(self, id: str) -> None: ...

    def stop(self, id: str) -> None: ...

    def run_command(self, id: str, command: str) -> subprocess.CompletedProcess: ...


@runtime_checkable
class GitHelperProtocol(Protocol):
    def request(
        self, repo: str, method: str, url: str, payload: dict | None
    ) -> dict: ...

    def auth_command(self, repo: str, args: list[str]) -> list[str]:
        """Adds credentials and author identity to a `git ...` argv."""
        ...

    def default_branch(self, repo: str) -> str: ...


@dataclass
class AgentContext:
    task_id: str
    repo: str
    git_helper: GitHelperProtocol
    sandbox_provider: SandboxProviderProtocol
    base_branch: str | None = None
    # Set before the provider creates the sandbox, so a failed start is still cleaned up
    sandbox_created: bool = False
    sandbox_ready: bool = False
    # Set when Agent._context starts cleaning up, after which no sandbox may be created
    closed: bool = False
    sandbox_lock: Lock = field(default_factory=Lock, repr=False, compare=False)
