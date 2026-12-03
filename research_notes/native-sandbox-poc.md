# PoC: native macOS sandbox via Virtualization.framework

Status 2026-12-04: removed. `core/sandbox/native.py`, the `kernel`/`initrd`/`rootfs`
settings and the `native` dependency extra are gone; Lima is the only VM provider.
Kept for the entitlement finding below, which still applies if this is revisited.

Goal: replace Lima with a native macOS sandbox provider using Apple's
Virtualization.framework, reached through pyobjc. Scope: macOS only.

## What was proven

- `pyobjc-framework-Virtualization` installs and imports on this machine (Darwin arm64).
- We can build a `VZVirtualMachineConfiguration` (Linux boot loader, virtio block root
  filesystem, virtio console, NAT networking, virtio-vsock) and call
  `validateWithError_`.
- Code: `backend/src/coding_agent/core/sandbox/native.py`. Optional dependency extra:
  `backend/pyproject.toml` → `[project.optional-dependencies] native`.

## Key finding: the entitlement gate

An unsigned Python process reaches the framework but validation fails:

```
VZErrorDomain Code=2 "The process doesn't have the
com.apple.security.virtualization entitlement."
```

So booting a VM requires the host process to carry the
`com.apple.security.virtualization` entitlement. A bare `python`/sidecar process can't
do it. The provider must run inside a signed, entitled host — the Tauri app or a signed
helper binary. This is the main integration constraint, not the pyobjc binding.

## What's still needed to make it a real provider

Updated 2026-12-02 against commit db54c7e. At that point `SandboxConfig` had `kernel`,
`initrd` and `rootfs`, and `main.py` picked the native provider when both paths existed,
falling back to Lima. All of that was removed on 2026-12-04. Everything below is still
open if the PoC is picked up again.

1. Entitled host: run the VM lifecycle in the signed Tauri app (or a signed helper) that
   holds the virtualization entitlement.
2. Guest assets: an arm64 Linux kernel (`vmlinuz`), initrd, and a root filesystem image
   with the toolchain (gcc/git/python/go/node/rust) the agent expects.
3. Command channel: a small guest agent over virtio-vsock that takes a command and
   returns exit code + stdout/stderr. `run_command` is a placeholder that raises until
   this exists. A virtio console (`hvc0`) is wired for early bring-up.
4. Async lifecycle: `startWithCompletionHandler_` / `requestStopWithCompletionHandler_`
   are async; integrate a dispatch/run-loop wait so `create`/`stop` block correctly.
5. Workspace sharing: map the per-sandbox workspace folder into the guest (virtio-fs
   `VZDirectoryShare` / `VZMultipleDirectoryShare`) so files persist like Lima's mount.

## Reproduce (historical; the module no longer exists)

```
cd backend
uv pip install pyobjc-framework-Virtualization
.venv/bin/python -c "from coding_agent.core.sandbox import native; native._virtualization()"
```

Validation of an empty config returns the entitlement error above, which confirms the
framework is reachable and shows the gate to clear next.
