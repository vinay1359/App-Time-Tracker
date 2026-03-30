#!/usr/bin/env python3
"""
Trackly Daemon - Background tracking process
This runs independently and continues even after the CLI closes.
When pystray is installed, a system tray icon shows session time and opens CMD/terminal for summaries.
"""

import sys
import signal
import platform
from pathlib import Path

# Configure UTF-8 encoding for Windows console
if platform.system() == 'Windows':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.tracker import TimeTracker
from backend.storage import DataStorage
from backend.process_manager import ProcessManager


def main():
    """Main daemon loop"""
    storage = DataStorage()
    tracker = TimeTracker(storage)
    process_mgr = ProcessManager()

    icon_holder = [None]

    # Register this process
    if not process_mgr.register_process():
        print("Tracker is already running!")
        sys.exit(1)

    # Setup graceful shutdown
    def shutdown_handler(signum, frame):
        if tracker.is_running:
            tracker.stop()
        process_mgr.unregister_process()
        if icon_holder[0]:
            try:
                icon_holder[0].stop()
            except Exception:
                pass
        sys.exit(0)

    # Register signal handlers
    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, shutdown_handler)

    # Start tracking
    tracker.start()

    print("Trackly daemon started successfully")
    print(f"PID: {process_mgr.get_running_pid()}")
    print("Tracking in background...")
    print("Use 'trackly stop' to stop tracking")
    print("Tray icon: hover for session time; menu opens today's summary in CMD/terminal")

    from backend.tray_icon import run_tray_or_fallback

    run_tray_or_fallback(tracker, process_mgr, storage, icon_holder)

    if tracker.is_running:
        tracker.stop()
    process_mgr.unregister_process()
    sys.exit(0)


if __name__ == "__main__":
    main()
