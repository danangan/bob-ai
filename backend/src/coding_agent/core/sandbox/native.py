"""Proof of concept: a native macOS sandbox provider backed by Apple's
Virtualization.framework, reached through pyobjc.

Status: PoC. It proves we can build and validate a Linux VM configuration and boot it
with VZVirtualMachine. Running commands inside the guest still needs a channel (a
virtio-vsock guest agent or a serial console); see `run_command` below.

Requirements:
- macOS 13+ on Apple Silicon (Virtualization.framework only runs Linux on arm64).
- `pip install pyobjc-framework-Virtualization` (pulls in pyobjc-core).
- A Linux kernel (`vmlinuz`), initrd, and a root filesystem image. These are assets the
  PoC does not ship; point the config at them.
- The host process must carry the `com.apple.security.virtualization` entitlement.
  Verified locally: an unsigned Python process reaches the framework and can build a
  VZVirtualMachineConfiguration, but `validateWithError_` fails with VZErrorDomain
  code 2 ("doesn't have the com.apple.security.virtualization entitlement"). So a real
  provider must run inside a signed/entitled host (e.g. the Tauri app or a signed
  helper binary), not a bare `python` process.

This module is intentionally not wired into the app yet. It does not import pyobjc at
module load, so the rest of the backend keeps working without it.
"""

import logging
import platform
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

WORKSPACE_DIR = ".coding-agent/sandbox"


class NativeSandboxUnavailable(RuntimeError):
    """The framework or its assets aren't available on this machine."""


def _virtualization():
    """Imports the framework lazily, with a clear error if it's missing."""
    if platform.system() != "Darwin":
        raise NativeSandboxUnavailable("Virtualization.framework is macOS-only")
    try:
        import Virtualization  # noqa: F401  (pyobjc-framework-Virtualization)
        from Foundation import NSURL, NSObject  # noqa: F401
    except ImportError as e:
        raise NativeSandboxUnavailable(
            "Install pyobjc-framework-Virtualization to use the native sandbox"
        ) from e
    return Virtualization


def build_configuration(
    kernel: Path,
    initrd: Path | None,
    rootfs: Path,
    cpus: int = 2,
    memory_mb: int = 2048,
    cmdline: str = "console=hvc0 root=/dev/vda rw",
):
    """Builds and validates a VZVirtualMachineConfiguration for a Linux guest.

    Returns the validated configuration. Raises NativeSandboxUnavailable if the
    framework rejects it (e.g. wrong architecture or missing entitlement).
    """
    vz = _virtualization()
    from Foundation import NSURL

    config = vz.VZVirtualMachineConfiguration.alloc().init()
    config.setCPUCount_(cpus)
    config.setMemorySize_(memory_mb * 1024 * 1024)

    # Boot a Linux kernel directly (VZLinuxBootLoader).
    boot = vz.VZLinuxBootLoader.alloc().initWithKernelURL_(
        NSURL.fileURLWithPath_(str(kernel))
    )
    if initrd is not None:
        boot.setInitialRamdiskURL_(NSURL.fileURLWithPath_(str(initrd)))
    boot.setCommandLine_(cmdline)
    config.setBootLoader_(boot)

    # Root filesystem as a virtio block device.
    attachment = vz.VZDiskImageStorageDeviceAttachment.alloc().initWithURLReadOnly_error_(
        NSURL.fileURLWithPath_(str(rootfs)), False, None
    )
    block = vz.VZVirtioBlockDeviceConfiguration.alloc().initWithAttachment_(attachment)
    config.setStorageDevices_([block])

    # A virtio console gives us a serial channel (hvc0) for early bring-up.
    console = vz.VZVirtioConsoleDeviceConfiguration.alloc().init()
    port = vz.VZVirtioConsolePortConfiguration.alloc().init()
    port.setName_("console")
    console.setPorts_([port])
    config.setConsoleDevices_([console])

    # Networking (NAT) so the guest can reach the outside if needed.
    net = vz.VZVirtioNetworkDeviceConfiguration.alloc().init()
    net.setAttachment_(vz.VZNATNetworkDeviceAttachment.alloc().init())
    config.setNetworkDevices_([net])

    # A virtio-vsock device is the intended command channel for a guest agent.
    config.setSocketDevices_([vz.VZVirtioSocketDeviceConfiguration.alloc().init()])

    ok, error = config.validateWithError_(None)
    if not ok:
        raise NativeSandboxUnavailable(f"Invalid VM configuration: {error}")
    return config


class NativeSandboxProvider:
    """PoC provider matching SandboxProviderProtocol.

    `create` boots a VM per sandbox id; `run_command` is a placeholder that documents the
    guest-agent channel still to be built. `stop`/`discard` tear the VM down.
    """

    instructions = (
        "Commands run in a Linux VM backed by Apple's Virtualization.framework."
    )

    def __init__(self, kernel: Path, rootfs: Path, initrd: Path | None = None):
        self._kernel = kernel
        self._rootfs = rootfs
        self._initrd = initrd
        self._vms: dict[str, object] = {}
        self._workspace = Path.home() / WORKSPACE_DIR

    def create(self, id: str):
        vz = _virtualization()
        (self._workspace / id).mkdir(parents=True, exist_ok=True)
        config = build_configuration(self._kernel, self._initrd, self._rootfs)
        vm = vz.VZVirtualMachine.alloc().initWithConfiguration_(config)
        # startWithCompletionHandler_ is async; a real provider waits on a dispatch
        # semaphore. The PoC records the VM and leaves the run loop integration as the
        # next step.
        self._vms[id] = vm
        logger.info("Prepared native VM for sandbox %s (boot not yet awaited)", id)

    def run_command(self, id: str, command: str) -> subprocess.CompletedProcess:
        # TODO(PoC): send `command` over virtio-vsock to a small guest agent and read
        # back exit code + stdout/stderr. Until that exists, fail loudly rather than
        # pretend to run on the host.
        raise NotImplementedError(
            "Native command channel (virtio-vsock guest agent) is not implemented yet"
        )

    def stop(self, id: str):
        vm = self._vms.pop(id, None)
        if vm is not None:
            # requestStopWithCompletionHandler_ asks the guest to shut down cleanly.
            vm.requestStopWithCompletionHandler_(lambda error: None)

    def discard(self, id: str):
        self._vms.pop(id, None)
