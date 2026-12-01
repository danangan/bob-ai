import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from coding_agent.core.sandbox import cleanup
from coding_agent.core.sandbox.lima import VM_PREFIX, WORKSPACE_DIR

OLD = 48
RECENT = 2


class Host:
    def __init__(self, home: Path):
        self.workspaces = home / WORKSPACE_DIR
        self.workspaces.mkdir()
        self.lima = home / ".lima"
        self.lima.mkdir()
        self.vms: list[dict] = []
        self.deleted: list[str] = []
        self.undeletable: set[str] = set()

    def _make(self, path: Path, hours: float) -> Path:
        path.mkdir()
        (path / "file").write_text("x")
        used = time.time() - hours * 3600
        os.utime(path, (used, used))
        return path

    def add_workspace(self, name: str, hours: float = OLD) -> Path:
        return self._make(self.workspaces / name, hours)

    def add_vm(self, name: str, hours: float = OLD, status: str = "Stopped"):
        path = self._make(self.lima / name, hours)
        self.vms.append({"name": name, "dir": str(path), "status": status})

    def run(self, args, **kwargs):
        if args == ["limactl", "list", "--json"]:
            output = "".join(json.dumps(vm) + "\n" for vm in self.vms)
            return subprocess.CompletedProcess(args, 0, stdout=output)
        assert args[:3] == ["limactl", "delete", "--tty=false"]
        assert len(args) == 4
        if args[3] in self.undeletable:
            raise subprocess.CalledProcessError(1, args)
        self.deleted.append(args[3])
        return subprocess.CompletedProcess(args, 0)


@pytest.fixture
def host(tmp_path, monkeypatch):
    host = Host(tmp_path)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(cleanup.shutil, "which", lambda name: name)
    monkeypatch.setattr(cleanup.subprocess, "run", host.run)
    return host


def run(monkeypatch, *args: str):
    monkeypatch.setattr(sys, "argv", ["cleanup-sandboxes", *args])
    cleanup.main()


def vm_name(task_id: str) -> str:
    return f"{VM_PREFIX}-{task_id[:12]}"


API_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
EVAL_ID = "bbbbbbbbbbbb4bbb8bbbbbbbbbbbbbbb"


def test_previews_by_default(host, monkeypatch, capsys):
    workspace = host.add_workspace(API_ID)
    host.add_vm(vm_name(API_ID))
    run(monkeypatch)
    assert workspace.exists()
    assert host.deleted == []
    assert "Would delete 1" in capsys.readouterr().out


@pytest.mark.parametrize("task_id", [API_ID, EVAL_ID])
def test_deletes_stale_vm_and_workspace(host, monkeypatch, task_id):
    workspace = host.add_workspace(task_id)
    host.add_vm(vm_name(task_id))
    run(monkeypatch, "--delete")
    assert host.deleted == [vm_name(task_id)]
    assert not workspace.exists()


def test_deletes_vm_or_workspace_left_on_its_own(host, monkeypatch):
    workspace = host.add_workspace(API_ID)
    host.add_vm(vm_name(EVAL_ID))
    run(monkeypatch, "--delete")
    assert host.deleted == [vm_name(EVAL_ID)]
    assert not workspace.exists()


@pytest.mark.parametrize(
    ("status", "vm_hours", "workspace_hours"),
    [
        ("Running", OLD, OLD),
        ("Broken", OLD, OLD),
        ("Stopped", RECENT, OLD),
        ("Stopped", OLD, RECENT),
    ],
)
def test_keeps_active_or_recent(host, monkeypatch, status, vm_hours, workspace_hours):
    workspace = host.add_workspace(API_ID, workspace_hours)
    host.add_vm(vm_name(API_ID), vm_hours, status)
    run(monkeypatch, "--delete")
    assert host.deleted == []
    assert workspace.exists()


def test_ignores_anything_not_named_like_a_sandbox(host, monkeypatch, tmp_path):
    other = host.add_workspace("netcheck0000")
    target = tmp_path / "target"
    target.mkdir()
    link = host.workspaces / EVAL_ID
    link.symlink_to(target)
    for name in ("default", f"{VM_PREFIX}-mine", f"my-{vm_name(API_ID)}"):
        host.add_vm(name)
    run(monkeypatch, "--delete")
    assert host.deleted == []
    assert other.exists() and link.is_symlink() and target.exists()


def test_failed_vm_delete_keeps_its_workspace_and_continues(host, monkeypatch):
    kept = host.add_workspace(EVAL_ID)
    host.add_vm(vm_name(EVAL_ID))
    removed = host.add_workspace(API_ID)
    host.add_vm(vm_name(API_ID))
    host.undeletable.add(vm_name(EVAL_ID))
    with pytest.raises(SystemExit, match="1"):
        run(monkeypatch, "--delete")
    assert kept.exists()
    assert not removed.exists()


def test_hours_changes_the_cutoff(host, monkeypatch):
    workspace = host.add_workspace(API_ID, RECENT)
    run(monkeypatch, "--delete", "--hours", "1")
    assert not workspace.exists()


@pytest.mark.parametrize("hours", ["0", "-1", "nan"])
def test_rejects_unsafe_hours(host, monkeypatch, hours):
    workspace = host.add_workspace(API_ID)
    with pytest.raises(SystemExit):
        run(monkeypatch, "--delete", f"--hours={hours}")
    assert workspace.exists()
