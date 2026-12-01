import os
import signal
import stat
import subprocess
import sys
import time

from coding_agent import service_log


def test_service_logs_to_the_file_and_ignores_closed_stdin(tmp_path):
    log = tmp_path / "api.log"
    log.write_text("earlier\n")
    script = (
        "import subprocess, sys, time, types\n"
        "from coding_agent import sidecar\n"
        "def api():\n"
        "    print('from the service', flush=True)\n"
        "    subprocess.run(['echo', 'from its command'])\n"
        "    time.sleep(60)\n"
        "main = types.SimpleNamespace(api=api, run=None, worker=None)\n"
        "sys.modules['coding_agent.main'] = main\n"
        "sys.argv = ['sidecar', 'api', '--service', sys.argv[1]]\n"
        "sidecar.main()\n"
    )
    # launchd's stdin is /dev/null
    process = subprocess.Popen(
        [sys.executable, "-c", script, str(log)], stdin=subprocess.DEVNULL
    )
    try:
        deadline = time.monotonic() + 15
        while "command" not in log.read_text():
            assert time.monotonic() < deadline
            time.sleep(0.05)
        time.sleep(0.5)
        assert process.poll() is None
        process.terminate()
        assert process.wait(10) == -signal.SIGTERM
    finally:
        process.kill()
    assert log.read_text() == "earlier\nfrom the service\nfrom its command\n"
    assert stat.S_IMODE(log.stat().st_mode) == 0o600


def test_large_logs_are_rotated_while_they_are_open(tmp_path, monkeypatch):
    monkeypatch.setattr(service_log, "MAX_BYTES", 10)
    log, old = tmp_path / "api.log", tmp_path / "api.old.log"
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, b"0123456789")
        service_log.rotate(log)
        assert not old.exists()

        os.write(fd, b"!")
        service_log.rotate(log)
        os.write(fd, b"new")
    finally:
        os.close(fd)
    assert (old.read_text(), log.read_text()) == ("0123456789!", "new")
    assert stat.S_IMODE(old.stat().st_mode) == 0o600


def test_service_and_its_commands_stop_if_the_launcher_is_killed(tmp_path):
    log = tmp_path / "worker.log"
    service = (
        "import subprocess, sys, types\n"
        "from coding_agent import sidecar\n"
        "def worker():\n"
        "    print('started', flush=True)\n"
        "    subprocess.run(['sleep', '300'])\n"
        "main = types.SimpleNamespace(api=None, run=None, worker=worker)\n"
        "sys.modules['coding_agent.main'] = main\n"
        f"sys.argv = ['sidecar', 'worker', '--service', {str(log)!r}]\n"
        "sidecar.main()\n"
    )
    launcher = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import subprocess, sys; subprocess.run([sys.executable, *sys.argv[1:]])",
            "-c",
            service,
        ],
        start_new_session=True,
    )

    def members():
        result = subprocess.run(
            ["ps", "-axo", "pgid=,stat="], capture_output=True, text=True, check=True
        )
        rows = [line.split() for line in result.stdout.splitlines()]
        return [r for r in rows if r[0] == str(launcher.pid) and r[1][0] != "Z"]

    def wait_until(condition):
        deadline = time.monotonic() + 15
        while not condition():
            assert time.monotonic() < deadline
            time.sleep(0.05)

    try:
        wait_until(lambda: log.exists() and "started" in log.read_text())
        wait_until(lambda: len(members()) == 3)
        # Only the launcher, like launchd
        launcher.kill()
        launcher.wait()
        wait_until(lambda: not members())
    finally:
        if members():
            os.killpg(launcher.pid, signal.SIGKILL)
