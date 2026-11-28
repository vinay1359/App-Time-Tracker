import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import psutil
import pytest

from backend.process_manager import ProcessManager
from backend.file_lock import FileLock


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.platform_utils.get_data_directory", lambda: str(tmp_path / "data"))
    instance = ProcessManager()
    yield instance
    instance.cleanup()


def record(manager, pid=54321, created=123.0):
    state = {
        "pid": pid,
        "create_time": created,
        "script": str(Path(__file__).resolve().parents[1] / "trackly_daemon.py"),
        "started_at": "2026-01-01T00:00:00",
        "status": "running",
        "tracking_error": None,
    }
    manager.pid_file.write_text(str(pid))
    manager.state_file.write_text(json.dumps(state))
    return state


def fake_process(monkeypatch, cmdline, created=123.0, wait=None):
    process = SimpleNamespace(
        cmdline=lambda: cmdline,
        create_time=lambda: created,
        name=lambda: "python.exe",
        cwd=lambda: str(Path.cwd()),
        wait=wait or (lambda **kwargs: 0),
        terminate=lambda: pytest.fail("Must not terminate a process"),
        kill=lambda: pytest.fail("Must not kill a process"),
    )
    monkeypatch.setattr(psutil, "pid_exists", lambda pid: True)
    monkeypatch.setattr(psutil, "Process", lambda pid: process)
    return process


@pytest.mark.parametrize("cmdline", [
    [],
    ["python.exe"],
    ["python.exe", "unrelated.py", "--log", "trackly_daemon.log"],
    ["python.exe", "unrelated.py", "trackly_daemon.py"],
    ["python.exe", "-c", "print('trackly_daemon.py')"],
    ["python.exe", str(Path("elsewhere") / "trackly_daemon.py")],
])
def test_unrelated_process_is_never_a_daemon(manager, monkeypatch, cmdline):
    record(manager)
    fake_process(monkeypatch, cmdline)
    assert manager.is_running() is False
    assert manager.stop_running_process() is False
    assert manager.pid_file.read_text() == "54321"


def test_reused_pid_is_not_a_daemon(manager, monkeypatch):
    state = record(manager)
    fake_process(monkeypatch, ["python.exe", state["script"]], created=124.0)
    assert manager.is_running() is False
    assert manager.stop_running_process() is False


def test_running_pid_uses_one_validated_snapshot(manager, monkeypatch):
    state = record(manager)
    process = fake_process(monkeypatch, ["python.exe", state["script"]])

    def command_line():
        manager.pid_file.write_text("99999")
        return ["python.exe", state["script"]]

    process.cmdline = command_line
    assert manager.get_running_pid() == 54321


def test_permission_denial_does_not_report_stop_or_remove_owner(manager, monkeypatch):
    state = record(manager)
    process = fake_process(monkeypatch, ["python.exe", state["script"]])

    def denied(**kwargs):
        raise psutil.AccessDenied(54321)

    process.wait = denied
    process.terminate = denied
    assert manager.stop_running_process() is False
    assert manager.pid_file.exists()


def test_stop_requests_exact_identity_and_waits_for_exit(manager, monkeypatch):
    state = record(manager)

    def exited(**kwargs):
        request = json.loads((manager.state_dir / "stop_request.json").read_text())
        assert request == {key: state[key] for key in ("pid", "create_time", "script")}
        manager.state_file.write_text(json.dumps(dict(state, status="stopped")))
        return 0

    fake_process(monkeypatch, ["python.exe", state["script"]], wait=exited)
    assert manager.stop_running_process() is True
    # Only the owner may remove its record.
    assert manager.pid_file.exists()


@pytest.mark.parametrize(("exitcode", "status"), [(1, "running"), (0, "running"), (1, "stopped")])
def test_stop_rejects_crash_or_missing_flush_acknowledgment(manager, monkeypatch, exitcode, status):
    state = record(manager)

    def exited(**kwargs):
        manager.state_file.write_text(json.dumps(dict(state, status=status)))
        return exitcode

    fake_process(monkeypatch, ["python.exe", state["script"]], wait=exited)
    assert manager.stop_running_process() is False


def test_disappeared_process_without_flush_acknowledgment_is_not_success(manager, monkeypatch):
    state = record(manager)

    def disappeared(**kwargs):
        raise psutil.NoSuchProcess(state["pid"])

    fake_process(monkeypatch, ["python.exe", state["script"]], wait=disappeared)
    assert manager.stop_running_process() is False


def test_stop_timeout_preserves_owner(manager, monkeypatch):
    state = record(manager)

    def timed_out(**kwargs):
        raise psutil.TimeoutExpired(5, pid=54321)

    fake_process(monkeypatch, ["python.exe", state["script"]], wait=timed_out)
    assert manager.stop_running_process() is False
    assert manager.pid_file.exists()


@pytest.mark.parametrize("exitcode", [0, 1])
def test_stop_reports_final_save_failure(manager, monkeypatch, exitcode):
    state = record(manager)

    def exited(**kwargs):
        manager.state_file.write_text(json.dumps(dict(
            state, status="stopped", tracking_error="Could not save tracking data",
        )))
        manager.pid_file.unlink()
        return exitcode

    fake_process(monkeypatch, ["python.exe", state["script"]], wait=exited)
    assert manager.stop_running_process() is False


def test_stop_does_not_accept_another_daemons_flush_acknowledgment(manager, monkeypatch):
    state = record(manager)

    def exited(**kwargs):
        manager.state_file.write_text(json.dumps(dict(
            state, create_time=state["create_time"] + 1, status="stopped",
        )))
        return 0

    fake_process(monkeypatch, ["python.exe", state["script"]], wait=exited)
    assert manager.stop_running_process() is False


def test_process_info_includes_tracking_error(manager, monkeypatch):
    state = record(manager)
    manager.state_file.write_text(json.dumps(dict(state, tracking_error="Could not save tracking data")))
    process = fake_process(monkeypatch, ["python.exe", state["script"]])
    process.status = lambda: "running"
    process.cpu_percent = lambda **kwargs: 0
    process.memory_info = lambda: SimpleNamespace(rss=1024)
    assert manager.get_process_info()["tracking_error"] == "Could not save tracking data"


def test_owner_publishes_and_clears_tracking_error_only_when_changed(manager, monkeypatch):
    assert manager.register_process() is True
    manager.update_tracking_error("Could not save tracking data")
    assert json.loads(manager.state_file.read_text())["tracking_error"] == "Could not save tracking data"
    original = manager.state_file.read_bytes()
    with monkeypatch.context() as patch:
        patch.setattr("backend.process_manager.atomic_write_json", lambda *args: pytest.fail("Unchanged error rewrote state"))
        manager.update_tracking_error("Could not save tracking data")
    assert manager.state_file.read_bytes() == original
    manager.update_tracking_error(None)
    assert json.loads(manager.state_file.read_text())["tracking_error"] is None


@pytest.mark.parametrize("final_error", [None, "final save failed"])
@pytest.mark.parametrize("diagnostic_failure", ["read", "write"])
def test_stop_uses_final_flush_outcome_when_diagnostic_io_fails(
    manager, monkeypatch, final_error, diagnostic_failure,
):
    assert manager.register_process() is True
    if final_error is None:
        manager.update_tracking_error("checkpoint failed")
    state = json.loads(manager.state_file.read_text())
    requester = ProcessManager()

    def unavailable(*args, **kwargs):
        raise OSError("temporary diagnostic failure")

    def exited(**kwargs):
        """POSIX wait for a non-child has no exit code."""
        with monkeypatch.context() as patch:
            if diagnostic_failure == "read":
                patch.setattr(manager, "_read_state", unavailable)
            else:
                patch.setattr("backend.process_manager.atomic_write_json", unavailable)
            with pytest.raises(OSError, match="temporary diagnostic failure"):
                manager.update_tracking_error(final_error)
        assert manager.unregister_process() is True

    fake_process(
        monkeypatch, ["python", state["script"]], created=state["create_time"], wait=exited,
    )
    assert requester.stop_running_process() is (final_error is None)
    stopped = json.loads(manager.state_file.read_text())
    assert stopped["status"] == "stopped"
    assert stopped["tracking_error"] == final_error
    assert not manager.pid_file.exists()


def test_new_registration_clears_previous_owners_tracking_error(manager):
    assert manager.register_process() is True
    manager.update_tracking_error("previous final save failed")
    assert manager.unregister_process() is True
    assert manager.register_process() is True
    assert manager.unregister_process() is True
    assert json.loads(manager.state_file.read_text())["tracking_error"] is None


def test_unregistered_manager_cannot_remove_another_owner(manager):
    record(manager)
    assert manager.unregister_process() is False
    assert manager.pid_file.exists()


@pytest.mark.parametrize("relative_script", [False, True])
def test_unlocked_legacy_daemon_blocks_new_owners_and_history_writes(manager, monkeypatch, relative_script):
    state = record(manager)
    del state["create_time"]
    manager.state_file.write_text(json.dumps(state))
    original_state = manager.state_file.read_bytes()
    original_pid = manager.pid_file.read_bytes()
    script = "trackly_daemon.py" if relative_script else state["script"]
    process = fake_process(monkeypatch, ["python.exe", script])

    def command_line():
        probe = FileLock(manager.lock_file)
        try:
            with pytest.raises(BlockingIOError):
                probe.acquire(blocking=False)
        finally:
            probe.release()
        return ["python.exe", script]

    process.cmdline = command_line
    assert manager.register_process() is False
    with pytest.raises(RuntimeError, match="(?i)stop tracking"):
        with manager.history_write_access():
            pytest.fail("History changed while an older daemon was still running")
    assert manager.state_file.read_bytes() == original_state
    assert manager.pid_file.read_bytes() == original_pid
    with FileLock(manager.lock_file):
        pass


@pytest.mark.parametrize("script", ["unrelated.py", str(Path("elsewhere") / "trackly_daemon.py")])
def test_unlocked_legacy_state_with_unrelated_pid_does_not_block(manager, monkeypatch, script):
    state = record(manager)
    del state["create_time"]
    manager.state_file.write_text(json.dumps(state))
    fake_process(monkeypatch, ["python.exe", script, "trackly_daemon.py"])
    with manager.history_write_access():
        pass
    assert manager.register_process() is True


def test_unlocked_legacy_process_access_denial_preserves_ownership(manager, monkeypatch):
    state = record(manager)
    del state["create_time"]
    manager.state_file.write_text(json.dumps(state))
    original_state = manager.state_file.read_bytes()
    original_pid = manager.pid_file.read_bytes()

    def denied(pid):
        raise psutil.AccessDenied(pid)

    monkeypatch.setattr(psutil, "Process", denied)
    assert manager.register_process() is False
    with pytest.raises(RuntimeError, match="(?i)stop tracking"):
        with manager.history_write_access():
            pytest.fail("History changed when the old process could not be inspected")
    assert manager.state_file.read_bytes() == original_state
    assert manager.pid_file.read_bytes() == original_pid


def test_registration_and_manual_history_writes_share_ownership(manager):
    other = ProcessManager()
    try:
        assert manager.register_process() is True
        assert other.register_process() is False
        with pytest.raises(RuntimeError, match="(?i)stop tracking"):
            with other.history_write_access():
                pytest.fail("History changed while tracking")
        assert manager.unregister_process() is True
        with other.history_write_access():
            assert manager.register_process() is False
        assert manager.register_process() is True
    finally:
        other.cleanup()


def test_owner_cleanup_leaves_replaced_identity_intact(manager):
    assert manager.register_process() is True
    record(manager, pid=99999)
    assert manager.unregister_process() is False
    assert manager.pid_file.read_text() == "99999"


def test_history_lock_releases_after_error(manager):
    with pytest.raises(ValueError):
        with manager.history_write_access():
            raise ValueError("operation failed")
    assert manager.register_process() is True


def test_registration_lock_io_error_preserves_boolean_api(manager, monkeypatch):
    def inaccessible(*args, **kwargs):
        raise PermissionError("Ownership file cannot be opened")

    monkeypatch.setattr(manager._lock, "acquire", inaccessible)
    assert manager.register_process() is False


def test_file_lock_context_and_nonblocking_contract(tmp_path):
    path = tmp_path / "config.lock"
    first = FileLock(path)
    second = FileLock(path)
    with first:
        with pytest.raises(BlockingIOError):
            second.acquire(blocking=False)
    first.release()
    with second:
        with pytest.raises(BlockingIOError):
            first.acquire(blocking=False)
    second.release()
    assert path.read_bytes() == b"\0"


def test_file_lock_blocks_by_default_until_owner_releases(tmp_path):
    path = tmp_path / "config.lock"
    entered = threading.Event()

    def writer():
        with FileLock(path):
            entered.set()

    with FileLock(path):
        thread = threading.Thread(target=writer, daemon=True)
        thread.start()
        assert not entered.wait(0.05)
    assert entered.wait(5)
    thread.join(timeout=5)
    assert not thread.is_alive()


def test_stop_request_only_matches_the_registered_owner(manager):
    assert manager.register_process() is True
    state = json.loads(manager.state_file.read_text())
    identity = {key: state[key] for key in ("pid", "create_time", "script")}
    manager.stop_file.write_text(json.dumps(dict(identity, create_time=state["create_time"] - 1)))
    assert manager.stop_requested() is False
    manager.stop_file.write_text(json.dumps(identity))
    assert manager.stop_requested() is True
    manager.stop_file.write_text("{")
    assert manager.stop_requested() is False


def test_real_subprocess_registration_is_exclusive_and_crash_releases_lock(tmp_path):
    code = """
import sys
from pathlib import Path
import backend.platform_utils
backend.platform_utils.get_data_directory = lambda: str(Path(sys.argv[1]) / 'data')
from backend.process_manager import ProcessManager
manager = ProcessManager()
(Path(sys.argv[1]) / sys.argv[2]).write_text(str(manager.register_process()))
sys.stdin.readline()
"""
    arguments = [sys.executable, "-c", code, str(tmp_path)]

    def launch(name):
        return subprocess.Popen(
            arguments + [name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )

    def result(name):
        path = tmp_path / name
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if path.exists() and path.read_text():
                return path.read_text()
            time.sleep(0.01)
        pytest.fail(f"Child did not publish {name}")

    first = launch("first_result")
    second = None
    third = None
    try:
        assert result("first_result") == "True"
        second = launch("second_result")
        assert result("second_result") == "False"
        second.communicate("\n", timeout=10)
        # Kill only our disposable child to prove OS ownership survives stale files.
        first.kill()
        first.communicate(timeout=10)
        third = launch("third_result")
        assert result("third_result") == "True"
        third.communicate("\n", timeout=10)
        assert (tmp_path / "tracker.lock").exists()
    finally:
        for child in (first, second, third):
            if child and child.poll() is None:
                child.kill()
                child.communicate(timeout=10)


def test_simultaneous_subprocess_registration_has_one_owner(tmp_path):
    code = """
import sys, time
from pathlib import Path
import backend.platform_utils
root, contender = Path(sys.argv[1]), sys.argv[2]
backend.platform_utils.get_data_directory = lambda: str(root / 'data')
from backend.process_manager import ProcessManager
manager = ProcessManager()
deadline = time.monotonic() + 10
while not (root / 'begin').exists():
    if time.monotonic() >= deadline:
        raise RuntimeError('Registration barrier timed out')
    time.sleep(0.01)
(root / contender).write_text(str(manager.register_process()))
sys.stdin.readline()
"""
    children = [
        subprocess.Popen(
            [sys.executable, "-c", code, str(tmp_path), name],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        for name in ("first", "second")
    ]
    try:
        (tmp_path / "begin").touch()
        results = [tmp_path / name for name in ("first", "second")]
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if all(path.exists() and path.read_text() for path in results):
                break
            time.sleep(0.01)
        assert sorted(path.read_text() for path in results) == ["False", "True"]
    finally:
        for child in children:
            if child.poll() is None:
                child.communicate("\n", timeout=10)
