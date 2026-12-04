"""Runs the real worker and run processes with a fake limactl, and kills them after each
DB commit and process start, and around each sandbox limactl command. check.py starts it.

Each test has its own HOME and database, and a PATH without the real limactl."""

import importlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType, SimpleNamespace

VM_PREFIX = "loom-code-sandbox"
TIMEOUT_SECONDS = 60
PARALLEL = min(8, os.cpu_count() or 1)

# A clone waits for gate-open if there's a gate, for 60 seconds at most. If there's a
# stop-fails, stopping a VM fails, but deleting it would still work.
FAKE_LIMACTL = """#!/bin/sh
for last; do :; done
vm="$TEST_DIR/vms/$last"
case "$1" in
list) echo "$FAKE_BASE" ;;
clone)
  if [ -e "$TEST_DIR/gate" ]; then
    : > "$TEST_DIR/clone-started"
    tries=0
    while [ ! -e "$TEST_DIR/gate-open" ] && [ $tries -lt 600 ]; do
      sleep 0.1
      tries=$((tries + 1))
    done
  fi
  : > "$vm" ;;
start) [ -e "$vm" ] ;;
stop) [ -e "$vm" ] && [ ! -e "$TEST_DIR/stop-fails" ] ;;
delete) rm -f "$vm" ;;
*) exit 1 ;;
esac
"""

# The task's instruction, the chat's message, and what else happens
SCENARIOS = {
    "run": {"task": "finish"},
    "failed run process": {"task": "exit"},
    "cancelled run": {"task": "hang", "cancel": True},
    "timed-out run": {"task": "hang", "timeout_seconds": 3},
    "reply": {"chat": "finish"},
    "cancelled reply": {"chat": "hang", "cancel": True},
    "run that can't stop its VM": {"task": "finish", "stop_fails": True},
    "reply that can't stop its VM": {"chat": "finish", "stop_fails": True},
    # Another worker was killed during a run and a reply
    "startup": {"task": "hang", "chat": "hang", "interrupted": True},
}


# ---- In the worker and run processes ----


def install_points(role: str, test_dir: Path):
    """Records each point, and kills this process at the chosen one."""
    from loom_code.core.worker import run_process
    from loom_code.core.sandbox import lima
    from loom_code.core.database.store import Store

    crash_at = int(os.environ["CRASH_AT"]) if os.environ["CRASH_ROLE"] == role else 0
    labels: list[str] = []
    seen: Counter[str] = Counter()
    lock = threading.Lock()

    def point(name: str):
        with lock:
            seen[name] += 1
            labels.append(f"{name} #{seen[name]}")
            path = test_dir / f"points-{role}-{os.environ['PHASE']}.json"
            path.write_text(json.dumps(labels))
            if len(labels) == crash_at:
                os.kill(os.getpid(), signal.SIGKILL)
                time.sleep(TIMEOUT_SECONDS)

    def store_method() -> str:
        frame = sys._getframe(1)
        while frame:
            code = frame.f_code
            is_store = Path(code.co_filename).name in ("store.py", "run_store.py")
            if is_store and not code.co_name.startswith("_"):
                return code.co_name
            frame = frame.f_back
        raise RuntimeError("Unknown DB commit")

    def record_commits(open_session):
        @contextmanager
        def open_and_record(self):
            with open_session(self) as session:
                yield session
                # What the commit would write
                session.flush()
                changes = session.connection().connection.driver_connection.total_changes
            if changes:
                point(f"after {store_method()}")

        return open_and_record

    run_limactl = lima.limactl

    def limactl_and_record(*args, **kwargs):
        is_sandbox = any(arg.startswith(VM_PREFIX) for arg in args)
        if is_sandbox:
            point(f"before limactl {args[0]}")
        result = run_limactl(*args, **kwargs)
        if is_sandbox:
            point(f"after limactl {args[0]}")
        return result

    def popen_and_record(*args, **kwargs):
        process = subprocess.Popen(*args, **kwargs)
        point("after Popen")
        return process

    Store._session = record_commits(Store._session)
    Store._transaction = record_commits(Store._transaction)
    lima.limactl = limactl_and_record
    run_process.subprocess = SimpleNamespace(
        Popen=popen_and_record,
        PIPE=subprocess.PIPE,
        TimeoutExpired=subprocess.TimeoutExpired,
    )


def create_stub_agent(test_dir: Path):
    """Only replaces the model. It uses the real ensure_sandbox and Agent._context."""
    from loom_code.core.agent.agent import Agent
    from loom_code.core.agent.tools import ensure_sandbox
    from loom_code.core.sandbox.lima import LimaSandboxProvider
    from langchain.messages import AIMessage

    class StubAgent(Agent):
        def __init__(self):
            self._git_helper = None

        def _work(self, kind: str, id: str, text: str, is_stopping=lambda: False):
            with self._context(id, "", LimaSandboxProvider()) as context:
                ensure_sandbox(context)
                if text == "hang":
                    (test_dir / f"ready-{kind}").touch()
                    # Like Agent.reply, which stops at the next step
                    deadline = time.monotonic() + TIMEOUT_SECONDS * 2
                    while not is_stopping() and time.monotonic() < deadline:
                        time.sleep(0.05)
                if text == "exit":
                    os._exit(3)

        def start_task(self, task_id, instruction, *args, **kwargs):
            self._work("run", task_id, instruction)
            return "done"

        def reply(self, chat_id, messages, *args, is_stopping=lambda: False, **kwargs):
            self._work("reply", chat_id, messages[-1].content, is_stopping)
            return [*messages, AIMessage("done")]

    return StubAgent()


def skip_tracing():
    """DeepEval takes several seconds to import, in every process."""
    for name in ("deepeval", "deepeval.integrations", "deepeval.integrations.langchain"):
        sys.modules[name] = ModuleType(name)
    sys.modules["deepeval.integrations.langchain"].CallbackHandler = object


def child(role: str, *args: str):
    test_dir = Path(os.environ["TEST_DIR"])
    if shutil.which("limactl") != str(test_dir / "bin/limactl"):
        sys.exit("Refusing to use the real limactl")
    if role == "run":
        (test_dir / "pids" / str(os.getpid())).touch()

    skip_tracing()
    from loom_code import sidecar
    from loom_code.core.chats import replies
    from loom_code.core.worker import run_process, worker

    app = importlib.import_module("loom_code.worker")
    check_source(app.__file__)
    worker.SCAN_SECONDS = 0.2
    worker.STOP_CHECK_SECONDS = 0.05
    run_process.POLL_SECONDS = 0.1
    replies.POLL_SECONDS = 0.1
    app._create_agent = lambda config: create_stub_agent(test_dir)
    app._run_command = lambda run_id: [sys.executable, __file__, "run", run_id]
    if timeout := os.environ.get("RUN_TIMEOUT_SECONDS"):
        execute_run = app.execute_run
        app.execute_run = lambda *args: execute_run(*args[:4], float(timeout) / 60)

    # Ignores setup, such as creating tables
    name = "run_worker" if role == "worker" else "do_run"
    start = getattr(app, name)

    def record_and_start(*args, **kwargs):
        install_points(role, test_dir)
        return start(*args, **kwargs)

    setattr(app, name, record_and_start)
    sys.argv = ["sidecar", role, *args]
    sidecar.main()


def check_source(file: str | None):
    source = Path(os.environ["SOURCE"]).resolve()
    if not file or not Path(file).resolve().is_relative_to(source):
        sys.exit(f"Testing the wrong code: {file} isn't in {source}")


# ---- In the test process ----


def wait_until(check, what: str):
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while not check():
        if time.monotonic() > deadline:
            raise RuntimeError(f"Timed out waiting for {what}")
        time.sleep(0.05)


def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class Worker:
    def __init__(self, test: "Test", phase: str, crash_role: str, crash_at: int):
        self.log = test.dir / f"worker-{phase}.log"
        with self.log.open("w") as log:
            self.process = subprocess.Popen(
                [sys.executable, __file__, "worker"],
                cwd=test.dir,
                env=test.env
                | {"PHASE": phase, "CRASH_ROLE": crash_role, "CRASH_AT": str(crash_at)},
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=log,
            )

    def is_ready(self) -> bool:
        return "Worker ready" in self.log.read_text()

    def kill(self):
        """Keeps stdin open until it's dead, so it can't stop normally."""
        self.process.kill()
        self.process.wait()

    def stop(self):
        """As the app does. The worker finishes its work first."""
        self.process.stdin.close()
        if self.process.wait(TIMEOUT_SECONDS) not in (0, -signal.SIGTERM):
            raise RuntimeError(f"The worker failed:\n{self.log.read_text()[-2000:]}")


class Test:
    def __init__(self, folder: str, task: str | None = None, chat: str | None = None):
        from loom_code.core.chats.models import ChatRequest
        from loom_code.core.sandbox.base_vm import _name
        from loom_code.core.chats.store import ChatStore
        from loom_code.core.tasks.models import TaskRequest
        from loom_code.core.tasks.run_store import RunStore
        from loom_code.core.tasks.store import TaskStore

        self.dir = Path(folder).resolve()
        for name in ("bin", "home", "pids", "tmp", "vms"):
            (self.dir / name).mkdir()
        limactl = self.dir / "bin/limactl"
        limactl.write_text(FAKE_LIMACTL)
        limactl.chmod(0o755)
        (self.dir / "empty.env").touch()
        database = self.dir / "test.db"
        # Not os.environ, which can have real keys
        self.env = {
            "PATH": f"{self.dir / 'bin'}:/usr/bin:/bin",
            "HOME": str(self.dir / "home"),
            "LIMA_HOME": str(self.dir / "home/.lima"),
            "TMPDIR": str(self.dir / "tmp"),
            "PYTHONPATH": os.environ["SOURCE"],
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "SOURCE": os.environ["SOURCE"],
            "TEST_DIR": str(self.dir),
            "FAKE_BASE": _name(),
            "DATABASE_PATH": str(database),
            "LOOM_CODE_ENV_FILE": str(self.dir / "empty.env"),
            "DEEPEVAL_DISABLE_DOTENV": "1",
            "DEEPEVAL_TELEMETRY_OPT_OUT": "1",
            "DEBUG": "false",
            "GH_AUTHOR_NAME": "test",
            "GH_AUTHOR_EMAIL": "test@example.invalid",
        }
        self.tasks, self.runs = TaskStore(database), RunStore(database)
        self.chats = ChatStore(database)
        self.task_id = task and self.tasks.create_task(
            TaskRequest(instruction=task, repo="test/test")
        )
        self.chat_id = chat and self.chats.create_chat(
            ChatRequest(message=chat), "stub"
        )
        self.workers: list[Worker] = []

    def start(self, phase: str, crash_role: str = "", crash_at: int = 0) -> Worker:
        worker = Worker(self, phase, crash_role, crash_at)
        self.workers.append(worker)
        return worker

    def close(self):
        for worker in self.workers:
            if worker.process.poll() is None:
                worker.kill()
            worker.process.stdin.close()
        # A stopped process can't see that its stdin has closed
        for pid in self.run_pids():
            try:
                os.kill(pid, signal.SIGCONT)
            except ProcessLookupError:
                pass
        (self.dir / "gate-open").touch()
        self.wait_for_run_processes()

    def run_pids(self) -> list[int]:
        return [int(path.name) for path in (self.dir / "pids").iterdir()]

    def wait_for_run_processes(self):
        wait_until(
            lambda: not any(is_running(pid) for pid in self.run_pids()),
            "run processes to stop",
        )

    def wait_for(self, name: str):
        wait_until((self.dir / name).exists, name)

    def has_ended(self) -> bool:
        statuses = []
        if self.task_id:
            statuses.append(self.tasks.get_task(self.task_id)["status"])
        if self.chat_id:
            statuses.append(self.chats.get_chat(self.chat_id)["messages"][-1]["status"])
        return not {"pending", "running", "cancelling"} & set(statuses)

    def finish(self, worker: Worker, cancel: bool = False):
        """Waits until the worker has died or has nothing left to do."""

        def is_done():
            if worker.process.poll() is not None:
                return True
            if cancel and (self.dir / "ready-run").exists():
                self.tasks.cancel_task(self.task_id)
            if cancel and (self.dir / "ready-reply").exists():
                self.chats.cancel_reply(self.chat_id)
            return worker.is_ready() and self.has_ended()

        wait_until(is_done, f"work to end. Log:\n{worker.log.read_text()[-2000:]}")

    def vms(self) -> list[str]:
        return [p.name for p in (self.dir / "vms").iterdir()]

    def points(self, role: str) -> list[str]:
        path = self.dir / f"points-{role}-crash.json"
        return json.loads(path.read_text()) if path.exists() else []


@contextmanager
def new_test(**kwargs):
    with tempfile.TemporaryDirectory(prefix="vm-cleanup-") as folder:
        test = Test(folder, **kwargs)
        try:
            yield test
        finally:
            test.close()


def run_scenario(name: str, role: str = "", crash_at: int = 0):
    """Returns the points in the worker and in the run's process, and any VMs that
    are left after another worker has started and finished everything."""
    options = SCENARIOS[name]
    cancel = options.get("cancel", False)
    with new_test(task=options.get("task"), chat=options.get("chat")) as test:
        if options.get("stop_fails"):
            (test.dir / "stop-fails").touch()
        if timeout := options.get("timeout_seconds"):
            test.env["RUN_TIMEOUT_SECONDS"] = str(timeout)
        if options.get("interrupted"):
            first = test.start("first")
            test.wait_for("ready-run")
            test.wait_for("ready-reply")
            first.kill()
            first.process.stdin.close()
            test.wait_for_run_processes()

        worker = test.start("crash", role, crash_at)
        test.finish(worker, cancel)
        if role == "worker":
            # It may have ended the work just before the point
            worker.process.wait(TIMEOUT_SECONDS)
            if worker.process.returncode != -signal.SIGKILL:
                raise RuntimeError(f"{name}: the worker didn't reach point {crash_at}")
            worker.process.stdin.close()
        else:
            worker.stop()
        # The late tests cover what happens if these are still running
        test.wait_for_run_processes()

        points = {role: test.points(role) for role in ("worker", "run")}
        if role and len(points[role]) != crash_at:
            raise RuntimeError(f"{name}: expected the {role} to stop at {crash_at}")
        recovery = test.start("recovery")
        test.finish(recovery, cancel)
        recovery.stop()
        return points, test.vms()


def late_run_process() -> bool:
    """The run's process is paused, so it can't react when its worker dies."""
    with new_test(task="hang") as test:
        (test.dir / "gate").touch()
        worker = test.start("first")
        test.wait_for("clone-started")
        [pid] = test.run_pids()
        os.kill(pid, signal.SIGSTOP)
        worker.kill()
        worker.process.stdin.close()
        recovery = test.start("recovery")
        test.finish(recovery)
        (test.dir / "gate-open").touch()
        wait_until(test.vms, "the clone")
        os.kill(pid, signal.SIGCONT)
        test.wait_for_run_processes()
        recovery.stop()
        return bool(test.vms())


def late_command(kind: str) -> bool:
    """Only the process that started the clone is killed."""
    with new_test(**{"task" if kind == "run" else "chat": "hang"}) as test:
        (test.dir / "gate").touch()
        worker = test.start("first")
        test.wait_for("clone-started")
        if kind == "run":
            [pid] = test.run_pids()
            os.kill(pid, signal.SIGKILL)
        else:
            worker.kill()
            worker.process.stdin.close()
            worker = test.start("recovery")
        test.finish(worker)
        (test.dir / "gate-open").touch()
        wait_until(test.vms, "the clone")
        worker.stop()
        return bool(test.vms())


def main():
    import loom_code

    check_source(loom_code.__file__)
    with ThreadPoolExecutor(PARALLEL) as pool:
        normal = dict(zip(SCENARIOS, pool.map(run_scenario, SCENARIOS)))
        left = [f"{name}: no crash" for name, (_, vms) in normal.items() if vms]
        crashes = [
            (name, role, i, label)
            for name, (points, _) in normal.items()
            for role, labels in points.items()
            for i, label in enumerate(labels, 1)
        ]
        results = pool.map(lambda crash: run_scenario(*crash[:3]), crashes)
        for (name, role, i, label), (points, vms) in zip(crashes, results):
            if points[role][i - 1] != label:
                raise RuntimeError(
                    f"{name}: {role} point {i} was {label}, but is now {points[role][i - 1]}"
                )
            if vms:
                left.append(f"{name}: {role} {label}")
        late = {
            "late run process": pool.submit(late_run_process),
            "late command: run": pool.submit(late_command, "run"),
            "late command: reply": pool.submit(late_command, "reply"),
        }
        left += [name for name, result in late.items() if result.result()]
    points = [f"{name}: {role} {label}" for name, role, _, label in crashes]
    print(json.dumps({"points": points, "left": left}))


if __name__ == "__main__":
    if sys.argv[1:]:
        child(*sys.argv[1:])
    else:
        main()
