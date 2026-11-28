#!/usr/bin/env python3
"""Trackly's background tracker with an optional system tray."""

import platform
from pathlib import Path
import signal
import sys
import threading

if platform.system() == "Windows":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

sys.path.insert(0, str(Path(__file__).parent))

from backend.tracker import TimeTracker
from backend.storage import DataStorage
from backend.process_manager import ProcessManager


def main():
    process_mgr = ProcessManager()
    if not process_mgr.register_process():
        print("Tracker is already running!")
        raise SystemExit(1)

    tracker = None
    icon_holder = [None]
    finished = threading.Event()
    monitor = None

    def stop_tracking():
        try:
            if tracker is not None:
                tracker.stop()
        finally:
            icon = icon_holder[0]
            if icon is not None:
                try:
                    icon.stop()
                except Exception:
                    pass

    def shutdown_handler(signum, frame):
        raise SystemExit(0)

    def report_tracking_error(error):
        try:
            return process_mgr.update_tracking_error(error)
        except (OSError, ValueError, TypeError):
            return False

    def watch_stop_request():
        reported_error = None
        while not finished.wait(0.2):
            current_error = tracker.last_error
            if current_error != reported_error:
                if report_tracking_error(current_error):
                    reported_error = current_error
            if process_mgr.stop_requested():
                try:
                    stop_tracking()
                except Exception as error:
                    report_tracking_error(tracker.last_error or str(error))
                return

    try:
        for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), shutdown_handler)
        storage = DataStorage()
        tracker = TimeTracker(storage)
        tracker.start()
        monitor = threading.Thread(target=watch_stop_request, daemon=True, name="TracklyStop")
        monitor.start()
        print("Trackly daemon started successfully")
        print(f"PID: {process_mgr.get_running_pid()}")
        print("Use 'trackly stop' to stop tracking")

        from backend.tray_icon import run_tray_or_fallback

        run_tray_or_fallback(tracker, process_mgr, storage, icon_holder)
    finally:
        finished.set()
        try:
            if monitor is not None:
                monitor.join()
            try:
                stop_tracking()
            except Exception as error:
                report_tracking_error(str(error))
                raise
            else:
                if tracker is not None:
                    report_tracking_error(tracker.last_error)
        finally:
            process_mgr.unregister_process()


if __name__ == "__main__":
    main()
