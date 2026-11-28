"""Daemon ownership, identity validation, and cooperative shutdown."""

import atexit
from contextlib import contextmanager
from datetime import datetime
import json
import os
from pathlib import Path
import signal
import sys
from typing import Dict, Optional

import psutil

from backend.file_lock import FileLock
from backend.file_utils import atomic_write_json


class ProcessManager:
    def __init__(self):
        from backend.platform_utils import get_data_directory

        self.state_dir = Path(get_data_directory()).parent
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.state_dir / "process_state.json"
        self.pid_file = self.state_dir / "trackly.pid"
        self.stop_file = self.state_dir / "stop_request.json"
        self.lock_file = self.state_dir / "tracker.lock"
        self._lock = FileLock(self.lock_file)
        self._owner = None
        self._tracking_error = None
        atexit.register(self.cleanup)

    @staticmethod
    def _daemon_script():
        return Path(__file__).resolve().parent.parent / "trackly_daemon.py"

    def _read_state(self, check_pid=True):
        with self.state_file.open(encoding="utf-8") as stream:
            state = json.load(stream)
        if not isinstance(state, dict):
            raise ValueError("Invalid daemon state")
        if type(state.get("pid")) is not int or state["pid"] <= 0:
            raise ValueError("Invalid daemon PID")
        if type(state.get("create_time")) not in (int, float):
            raise ValueError("Missing process creation time")
        if state.get("script") != str(self._daemon_script()):
            raise ValueError("Unexpected daemon script")
        if check_pid and int(self.pid_file.read_text(encoding="utf-8").strip()) != state["pid"]:
            raise ValueError("Daemon state and PID disagree")
        return state

    @staticmethod
    def _identity(state):
        return {key: state[key] for key in ("pid", "create_time", "script")}

    def _matches_daemon_script(self, process):
        cmdline = process.cmdline()
        # shortcut: manage script-first Python invocations; extend if launchers add interpreter flags.
        if len(cmdline) < 2 or cmdline[1].startswith("-"):
            return False
        script = Path(cmdline[1])
        if not script.is_absolute():
            script = Path(process.cwd()) / script
        return script.resolve() == self._daemon_script()

    def _unlocked_daemon_is_live(self):
        try:
            pid = int(self.pid_file.read_text(encoding="utf-8").strip())
            if pid <= 0:
                return False
            return self._matches_daemon_script(psutil.Process(pid))
        except (FileNotFoundError, ValueError, TypeError, psutil.NoSuchProcess):
            return False
        except (OSError, psutil.AccessDenied):
            return True

    def _running_process(self):
        try:
            state = self._read_state()
            if state.get("status") == "stopped":
                return None
            process = psutil.Process(state["pid"])
            if process.create_time() != state["create_time"]:
                return None
            if not self._matches_daemon_script(process):
                return None
            return state, process
        except (OSError, ValueError, TypeError, psutil.Error):
            return None

    def is_running(self) -> bool:
        return self._running_process() is not None

    def get_running_pid(self) -> Optional[int]:
        running = self._running_process()
        return running[0]["pid"] if running else None

    @contextmanager
    def history_write_access(self):
        lock = FileLock(self.lock_file)
        try:
            lock.acquire(blocking=False)
        except BlockingIOError as error:
            raise RuntimeError("Stop tracking before changing history.") from error
        try:
            if self._unlocked_daemon_is_live():
                raise RuntimeError("Stop tracking before changing history.")
            yield
        finally:
            lock.release()

    def register_process(self) -> bool:
        if self._owner is not None:
            return False
        try:
            self._lock.acquire(blocking=False)
        except BlockingIOError:
            return False
        except OSError as error:
            print(f"Error registering process: {error}")
            return False
        try:
            if self._unlocked_daemon_is_live():
                self._lock.release()
                return False
            state = {
                "pid": os.getpid(),
                "create_time": psutil.Process(os.getpid()).create_time(),
                "script": str(self._daemon_script()),
                "started_at": datetime.now().isoformat(),
                "python_version": sys.version,
                "command": " ".join(sys.argv),
                "status": "running",
                "tracking_error": None,
            }
            # Clear a previous owner's request before publishing the new identity.
            self.stop_file.unlink(missing_ok=True)
            atomic_write_json(self.state_file, state)
            atomic_write_json(self.pid_file, state["pid"])
            self._owner = self._identity(state)
            self._tracking_error = None
            return True
        except Exception as error:
            self._lock.release()
            print(f"Error registering process: {error}")
            return False

    def unregister_process(self) -> bool:
        if self._owner is None:
            return False
        try:
            state = self._read_state()
            if self._identity(state) != self._owner:
                return False
            state["stopped_at"] = datetime.now().isoformat()
            state["status"] = "stopped"
            state["tracking_error"] = self._tracking_error
            atomic_write_json(self.state_file, state)
            self.pid_file.unlink(missing_ok=True)
            self.stop_file.unlink(missing_ok=True)
            return True
        except (OSError, ValueError, TypeError) as error:
            print(f"Error unregistering process: {error}")
            return False
        finally:
            self._owner = None
            self._lock.release()

    def stop_requested(self) -> bool:
        if self._owner is None:
            return False
        try:
            with self.stop_file.open(encoding="utf-8") as stream:
                return json.load(stream) == self._owner
        except (OSError, ValueError):
            return False

    def update_tracking_error(self, error):
        if self._owner is None:
            return False
        self._tracking_error = error
        state = self._read_state()
        if self._identity(state) != self._owner:
            return False
        if state.get("tracking_error") != error:
            state["tracking_error"] = error
            atomic_write_json(self.state_file, state)
        return True

    def stop_running_process(self) -> bool:
        running = self._running_process()
        if running is None:
            return False
        state, process = running
        exitcode = None
        try:
            atomic_write_json(self.stop_file, self._identity(state))
            # Windows terminate() bypasses Python handlers and loses the final interval.
            # A timeout is failure, not permission to discard unsaved history.
            exitcode = process.wait(timeout=5)
        except psutil.NoSuchProcess:
            pass
        except (OSError, psutil.AccessDenied, psutil.TimeoutExpired) as error:
            print(f"Error stopping process: {error}")
            return False
        if exitcode not in (None, 0):
            return False
        try:
            stopped = self._read_state(check_pid=False)
            return (
                self._identity(stopped) == self._identity(state)
                and stopped.get("status") == "stopped"
                and not stopped.get("tracking_error")
            )
        except (OSError, ValueError, TypeError):
            return False

    def get_process_info(self) -> Optional[Dict]:
        running = self._running_process()
        if running is None:
            return None
        state, process = running
        try:
            started_at = state.get("started_at")
            return {
                "pid": state["pid"],
                "status": process.status(),
                "cpu_percent": process.cpu_percent(interval=0.1),
                "memory_mb": process.memory_info().rss / (1024 * 1024),
                "started_at": started_at,
                "uptime_seconds": (datetime.now() - datetime.fromisoformat(started_at)).total_seconds(),
                "command": state.get("command", ""),
                "tracking_error": state.get("tracking_error"),
            }
        except (ValueError, TypeError, psutil.Error):
            return None

    def cleanup(self):
        if self._owner is not None:
            self.unregister_process()

    def setup_signal_handlers(self, stop_callback):
        def signal_handler(signum, frame):
            stop_callback()
            raise SystemExit(0)

        try:
            for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
                if hasattr(signal, name):
                    signal.signal(getattr(signal, name), signal_handler)
        except Exception as error:
            print(f"Warning: Could not setup all signal handlers: {error}")
