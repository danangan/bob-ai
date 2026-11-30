import pathlib
import shutil
import subprocess

WORKSPACE_DIR = ".coding-agent-sandbox"
VM_PREFIX = "coding-agent-sandbox"
# Lima's socket path (~/.lima/<name>/ssh.sock.<16 chars>) must stay under 104 chars on macOS
VM_ID_LENGTH = 12


class LimaSandboxProvider:
    def __init__(
        self,
        workspace_dir=WORKSPACE_DIR,
        vm_instance_prefix=VM_PREFIX,
        template: str = "ubuntu-20.04",
    ):
        if not shutil.which("limactl"):
            raise RuntimeError("Lima is not installed in your system")

        self._workspace_dir = workspace_dir
        self._vm_instance_prefix = vm_instance_prefix
        self._template = template

    def _name(self, id: str):
        return f"{self._vm_instance_prefix}-{id[:VM_ID_LENGTH]}"

    def _workspace(self, id: str) -> pathlib.Path:
        return pathlib.Path.home() / self._workspace_dir / id

    def _run_cmd(self, args: list[str]):
        result = subprocess.run(args, check=False, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(
                f"{' '.join(args)} failed ({result.returncode}): {result.stderr.strip()}"
            )

    def create(self, id: str):
        path = self._workspace(id)
        path.mkdir(parents=True, exist_ok=True)

        instance_name = self._name(id)
        self._run_cmd(
            [
                "limactl",
                "create",
                "--tty=false",
                f"--name={instance_name}",
                f"--mount-only={path}:w",
                f"template:{self._template}",
            ]
        )
        self._run_cmd(["limactl", "start", "--tty=false", instance_name])

    def run_command(self, id: str, command: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                "limactl",
                "shell",
                f"--workdir={self._workspace(id)}",
                self._name(id),
                "bash",
                "-lc",
                command,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def stop(self, id: str):
        self._run_cmd(["limactl", "stop", self._name(id)])
