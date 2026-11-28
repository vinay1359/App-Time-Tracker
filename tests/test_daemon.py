import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

import pytest

import trackly_daemon
from backend.process_manager import ProcessManager


def test_daemon_flushes_before_releasing_ownership_when_tray_raises(monkeypatch):
    events = []

    class Tracker:
        is_running = False
        last_error = None

        def __init__(self, storage):
            pass

        def start(self):
            self.is_running = True

        def stop(self):
            events.append("flushed")
            self.is_running = False

    class Manager:
        def register_process(self):
            events.append("registered")
            return True

        def get_running_pid(self):
            return 12345

        def stop_requested(self):
            return False

        def unregister_process(self):
            events.append("released")

        def update_tracking_error(self, error):
            assert error is None

    def tray_failure(*args):
        raise RuntimeError("tray failed")

    monkeypatch.setattr(trackly_daemon, "TimeTracker", Tracker)
    monkeypatch.setattr(trackly_daemon, "DataStorage", lambda: None)
    monkeypatch.setattr(trackly_daemon, "ProcessManager", Manager)
    monkeypatch.setattr(trackly_daemon.signal, "signal", lambda *args: None)
    monkeypatch.setattr("backend.tray_icon.run_tray_or_fallback", tray_failure)
    with pytest.raises(RuntimeError, match="tray failed"):
        trackly_daemon.main()
    assert events == ["registered", "flushed", "released"]


@pytest.mark.parametrize("failures_before_stop", [1, 10])
def test_diagnostic_write_failure_does_not_disable_stop_polling(monkeypatch, failures_before_stop):
    stopped = threading.Event()
    published = []
    attempts = []
    polls = []
    released = []

    class Tracker:
        last_error = "checkpoint failed"

        def __init__(self, storage):
            pass

        def start(self):
            pass

        def stop(self):
            stopped.set()

    class Manager:
        def register_process(self):
            return True

        def get_running_pid(self):
            return 12345

        def update_tracking_error(self, error):
            attempts.append(error)
            if len(attempts) <= failures_before_stop:
                raise OSError("temporary diagnostic write failure")
            published.append(error)
            return True

        def stop_requested(self):
            polls.append(True)
            if len(polls) >= 3 and failures_before_stop == 1:
                assert published == ["checkpoint failed"], "Diagnostic write was not retried before stopping"
            return len(polls) >= 3

        def unregister_process(self):
            released.append(True)

    def tray(*args):
        assert stopped.wait(5), "Stop polling died after a diagnostic write failure"

    monkeypatch.setattr(trackly_daemon, "TimeTracker", Tracker)
    monkeypatch.setattr(trackly_daemon, "DataStorage", lambda: None)
    monkeypatch.setattr(trackly_daemon, "ProcessManager", Manager)
    monkeypatch.setattr(trackly_daemon.signal, "signal", lambda *args: None)
    monkeypatch.setattr("backend.tray_icon.run_tray_or_fallback", tray)
    trackly_daemon.main()
    assert len(polls) == 3
    if failures_before_stop == 1:
        assert "checkpoint failed" in published
    assert released == [True]


@pytest.mark.parametrize("save_failure", [False, True])
def test_final_diagnostic_failure_does_not_mask_flush_or_release(monkeypatch, save_failure):
    events = []

    class Tracker:
        last_error = None

        def __init__(self, storage):
            pass

        def start(self):
            pass

        def stop(self):
            events.append("flush")
            if save_failure:
                raise RuntimeError("final save failed")

    class Manager:
        def register_process(self):
            return True

        def get_running_pid(self):
            return 12345

        def stop_requested(self):
            return False

        def update_tracking_error(self, error):
            raise OSError("diagnostic write failed")

        def unregister_process(self):
            events.append("released")

    monkeypatch.setattr(trackly_daemon, "TimeTracker", Tracker)
    monkeypatch.setattr(trackly_daemon, "DataStorage", lambda: None)
    monkeypatch.setattr(trackly_daemon, "ProcessManager", Manager)
    monkeypatch.setattr(trackly_daemon.signal, "signal", lambda *args: None)
    monkeypatch.setattr("backend.tray_icon.run_tray_or_fallback", lambda *args: None)
    if save_failure:
        with pytest.raises(RuntimeError, match="final save failed"):
            trackly_daemon.main()
    else:
        trackly_daemon.main()
    assert events == ["flush", "released"]


@pytest.mark.parametrize("save_failure", [False, True])
def test_final_flush_outcome_survives_diagnostic_write_failure(tmp_path, monkeypatch, save_failure):
    monkeypatch.setattr("backend.platform_utils.get_data_directory", lambda: str(tmp_path / "data"))
    manager = ProcessManager()
    save_error = RuntimeError("final save failed")
    diagnostic_errors = []
    from backend.process_manager import atomic_write_json

    def diagnostic_write(path, value):
        if path == manager.state_file and value.get("status") == "running":
            diagnostic_errors.append(value["tracking_error"])
            raise OSError("diagnostic write failed")
        return atomic_write_json(path, value)

    class Tracker:
        last_error = None

        def __init__(self, storage):
            pass

        def start(self):
            pass

        def stop(self):
            if save_failure:
                raise save_error

    def tray(*args):
        monkeypatch.setattr("backend.process_manager.atomic_write_json", diagnostic_write)

    monkeypatch.setattr(trackly_daemon, "TimeTracker", Tracker)
    monkeypatch.setattr(trackly_daemon, "DataStorage", lambda: None)
    monkeypatch.setattr(trackly_daemon, "ProcessManager", lambda: manager)
    monkeypatch.setattr(trackly_daemon.signal, "signal", lambda *args: None)
    monkeypatch.setattr("backend.tray_icon.run_tray_or_fallback", tray)
    if save_failure:
        with pytest.raises(RuntimeError) as caught:
            trackly_daemon.main()
        assert caught.value is save_error
        assert diagnostic_errors == ["final save failed"]
    else:
        trackly_daemon.main()
    stopped = json.loads(manager.state_file.read_text())
    assert stopped["status"] == "stopped"
    assert stopped["tracking_error"] == ("final save failed" if save_failure else None)
    assert not manager.pid_file.exists()


@pytest.mark.parametrize(("tray_mode", "save_failure", "recover"), [
    ("fallback", False, False), ("blocked", False, False),
    ("fallback", True, False), ("fallback", True, True),
])
def test_real_daemon_cooperative_stop_flushes_final_interval(tmp_path, monkeypatch, tray_mode, save_failure, recover):
    """Run the real daemon/tracker/storage with synthetic windows and a temporary home."""
    startup = tmp_path / "startup"
    startup.mkdir()
    ready = tmp_path / "sampled"
    recovered = tmp_path / "recovered"
    root = tmp_path / "Trackly"
    # sitecustomize changes only the disposable child's platform inputs and tray.
    (startup / "sitecustomize.py").write_text(
        f"""
from pathlib import Path
import time
import backend.platform_utils as platform_utils
platform_utils.get_data_directory = lambda: {str(root / "data")!r}
import backend.tracker as tracker
from backend.config import TrackerConfig
tracker.ConfigStore.load = lambda self: TrackerConfig()
tracker.get_idle_seconds = lambda: 0
def window():
    Path({str(ready)!r}).write_text("ready")
    return ("Synthetic application", "No real window sampled")
tracker.get_active_window_info = window
if {save_failure!r}:
    import backend.storage as storage
    original_save = storage.DataStorage.save_date
    def save_date(self, *args):
        if not Path({str(recovered)!r}).exists():
            return False
        return original_save(self, *args)
    storage.DataStorage.save_date = save_date
    original_init = tracker.TimeTracker.__init__
    def init(self, storage):
        original_init(self, storage, check_interval=0.05, checkpoint_interval=0.05)
    tracker.TimeTracker.__init__ = init
import backend.tray_icon as tray
def run_tray(instance, manager, storage, holder):
    if {tray_mode!r} == "blocked":
        import threading
        ended = threading.Event()
        class Icon:
            def stop(self):
                ended.set()
        holder[0] = Icon()
        ended.wait(15)
    else:
        while instance.is_running:
            time.sleep(0.05)
tray.run_tray_or_fallback = run_tray
""", encoding="utf-8")
    environment = dict(os.environ)
    environment.update({
        "PYTHONPATH": os.pathsep.join([str(startup), str(Path(__file__).resolve().parents[1])]),
        "LOCALAPPDATA": str(tmp_path),
        "APPDATA": str(tmp_path),
        "HOME": str(tmp_path),
        "USERPROFILE": str(tmp_path),
    })
    monkeypatch.setattr("backend.platform_utils.get_data_directory", lambda: str(root / "data"))
    manager = ProcessManager()
    child = subprocess.Popen(
        [sys.executable, str(Path(trackly_daemon.__file__).resolve())],
        env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    stopper = None
    try:
        deadline = time.monotonic() + 10
        while not ready.exists() and child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)
        assert ready.exists(), child.communicate(timeout=5)
        state = json.loads(manager.state_file.read_text(encoding="utf-8"))
        # Windows venv redirectors can give Popen a different PID from Python's.
        assert manager.get_running_pid() == state["pid"]
        with pytest.raises(RuntimeError):
            with manager.history_write_access():
                pytest.fail("Daemon lost history ownership")
        if save_failure:
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                information = manager.get_process_info()
                if information and information.get("tracking_error"):
                    break
                time.sleep(0.02)
            assert information["tracking_error"]
            if recover:
                recovered.touch()
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    information = manager.get_process_info()
                    if information and information.get("tracking_error") is None:
                        break
                    time.sleep(0.02)
                assert information["tracking_error"] is None
        final_failure = save_failure and not recover
        # A sibling stopper leaves Popen as the sole reaper of the daemon on POSIX.
        stopper = subprocess.Popen(
            [
                sys.executable, "-c",
                "import sys; from backend.process_manager import ProcessManager; "
                "sys.exit(not ProcessManager().stop_running_process())",
            ],
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        stdout, stderr = child.communicate(timeout=10)
        stop_stdout, stop_stderr = stopper.communicate(timeout=10)
        assert stopper.returncode == int(final_failure), (stop_stdout, stop_stderr)
        assert (child.returncode == 0) is not final_failure, (stdout, stderr)
        history = list((root / "data").glob("*.json"))
        if final_failure:
            assert not history
            stopped = json.loads(manager.state_file.read_text(encoding="utf-8"))
            assert stopped["tracking_error"]
        else:
            assert len(history) == 1
            payload = json.loads(history[0].read_text(encoding="utf-8"))
            assert payload["apps"]["Synthetic application"]["time"] > 0
        diagnostics = manager.state_file.read_text(encoding="utf-8")
        assert "Synthetic application" not in diagnostics
        assert "No real window sampled" not in diagnostics
        assert not manager.pid_file.exists()
        with manager.history_write_access():
            pass
    finally:
        if child.poll() is None:
            child.kill()
            child.communicate(timeout=10)
        if stopper is not None and stopper.poll() is None:
            stopper.kill()
            stopper.communicate(timeout=10)
        manager.cleanup()
