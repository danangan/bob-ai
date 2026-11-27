import subprocess
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from .github import GitCredentialHelper


@runtime_checkable
class SandboxProviderProtocol(Protocol):
    def create(self, id: str) -> None: ...

    def stop(self, id: str) -> None: ...

    def run_command(self, id: str, command: str) -> subprocess.CompletedProcess: ...


@dataclass
class AgentContext:
    task_id: str
    repo: str
    github_helper: GitCredentialHelper
    sandbox_provider: SandboxProviderProtocol
