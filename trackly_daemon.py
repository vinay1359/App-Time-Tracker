#!/usr/bin/env python3
"""
Trackly Daemon - Background tracking process
This runs independently and continues even after the CLI closes
"""

import sys
import time
import signal
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.tracker import TimeTracker
from backend.storage import DataStorage
from backend.process_manager import ProcessManager


def main():
    """Main daemon loop"""
    # Initialize components
    storage = DataStorage()
    tracker = TimeTracker(storage)
    process_mgr = ProcessManager()
    
    # Register this process
    if not process_mgr.register_process():
        print("Tracker is already running!")
        sys.exit(1)
    
    # Setup graceful shutdown
    def shutdown_handler(signum, frame):
        print("\nShutting down tracker...")
        tracker.stop()
        process_mgr.unregister_process()
        sys.exit(0)
    
    # Register signal handlers
    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)
    if hasattr(signal, 'SIGBREAK'):
        signal.signal(signal.SIGBREAK, shutdown_handler)
    
    # Start tracking
    tracker.start()
    
    print("Trackly daemon started successfully")
    print(f"PID: {process_mgr.get_running_pid()}")
    print("Tracking in background...")
    print("Use 'trackly stop' to stop tracking")
    
    # Keep alive - daemon thread will do the work
    try:
        while tracker.is_running:
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown_handler(None, None)


if __name__ == "__main__":
    main()
