import os
import subprocess
import sys
from pathlib import Path

from .lima import WORKSPACE_DIR

# The worker's other variables include API keys, since DeepEval loads .env into them
ENV_NAMES = (
    "HOME",
    "USER",
    "LOGNAME",
    "SHELL",
    "TMPDIR",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "TERM",
)


def _search_path() -> str:
    path = os.environ.get("PATH", os.defpath)
    if sys.prefix == sys.base_prefix:
        return path
    # Otherwise `python` would be the backend's, and tasks could change its packages
    venv_bin = str(Path(sys.prefix) / "bin")
    return os.pathsep.join(p for p in path.split(os.pathsep) if p != venv_bin)


class WorkspaceSandboxProvider:
    """Gives each task a folder, but no isolation: its commands run directly on this
    computer as the current user."""

    instructions = (
        "There is no VM: commands run directly on the user's computer. Only create, "
        "change or delete files in the current folder. Don't use sudo, install "
        "anything outside the current folder, or read files unrelated to the task. "
        "Stop any background processes you start."
    )

    def __init__(self, root: Path | None = None):
        self._root = root or Path.home() / WORKSPACE_DIR

    def _env(self) -> dict[str, str]:
        env = {name: os.environ[name] for name in ENV_NAMES if name in os.environ}
        return env | {
            "PATH": _search_path(),
            # Keep git from using the user's identity and saved credentials
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            # Keep git from using a repo that contains the workspace, e.g. in $HOME
            "GIT_CEILING_DIRECTORIES": str(self._root),
        }

    def create(self, id: str):
        (self._root / id).mkdir(parents=True, exist_ok=True)

    def run_command(self, id: str, command: str) -> subprocess.CompletedProcess:
        args = ["bash", "-lc", command]
        workspace = self._root / id
        if not workspace.is_dir():
            return subprocess.CompletedProcess(args, 1, "", "Create the sandbox first")
        return subprocess.run(
            args,
            cwd=workspace,
            env=self._env(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )

    def stop(self, id: str):
        """Keeps the folder, as Lima does."""
