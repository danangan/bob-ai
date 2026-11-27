import os
import subprocess
from abc import ABC, abstractmethod
from functools import cache
from typing import Self

from testcontainers.core.container import DockerContainer


@cache
def _setup_container_runtime() -> None:
    """Points Testcontainers at Podman's socket when there's no Docker."""
    if os.environ.get("DOCKER_HOST") or os.path.exists("/var/run/docker.sock"):
        return
    try:
        socket = subprocess.run(
            [
                "podman",
                "machine",
                "inspect",
                "--format",
                "{{.ConnectionInfo.PodmanSocket.Path}}",
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as e:
        raise RuntimeError(
            "Failed to setup container runtime, make sure your container runtime is running"
        ) from e
    if not socket:
        return
    os.environ["DOCKER_HOST"] = f"unix://{socket}"
    # Ryuk doesn't work with Podman: stop() must be called to remove the container.
    os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")


class BaseTestContainer[Config](ABC):
    """Shared lifecycle: an idempotent start(), stop(), and use as a context manager."""

    def __init__(self, config: Config):
        self.config = config
        self._started: DockerContainer | None = None

    @abstractmethod
    def _create(self) -> DockerContainer:
        """Builds the (not yet started) container from `self.config`."""

    def _on_started(self) -> None:
        """Runs once after the container is ready."""

    def start(self) -> Self:
        if self._started is None:
            _setup_container_runtime()
            container = self._create().start()
            try:
                self._started = container
                self._on_started()
            except BaseException:
                self._started = None
                container.stop()
                raise
        return self

    def stop(self) -> None:
        started, self._started = self._started, None
        if started is not None:
            started.stop()

    def __enter__(self) -> Self:
        return self.start()

    def __exit__(self, *_) -> None:
        self.stop()

    @property
    def container(self) -> DockerContainer:
        if self._started is None:
            raise RuntimeError("Testcontainer is not ready, call start() first")
        return self._started

    def get_host(self) -> str:
        return self.container.get_container_host_ip()
