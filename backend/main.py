from backend.tracker import BackendTracker
import sys
from PyQt6.QtWidgets import QApplication

def main():
    # Check if we're running standalone (no GUI)
    if len(sys.argv) > 1 and sys.argv[1] == '--console':
        # Run in console mode without Qt
        tracker = BackendTracker(console_mode=True)
        tracker.start_tracking()
        # Keep running until stopped
        try:
            while not tracker.stop_tracking:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            tracker.stop()
    else:
        # Run with minimal Qt app for timer support
        app = QApplication(sys.argv)
        tracker = BackendTracker()
        tracker.start_tracking()
        sys.exit(app.exec())

if __name__ == "__main__":
    main()
