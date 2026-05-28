"""
Time Tracker - Core tracking engine for Trackly

Monitors active windows and tracks application usage.
Designed to run efficiently in the background.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, Callable, Any
from collections import defaultdict

try:
    import psutil
    from backend.config import ConfigStore, TrackerConfig
    from backend.platform_utils import (
        get_active_window_info,
        get_idle_seconds,
        check_platform_dependencies,
    )
except ImportError as e:
    raise ImportError(
        f"Missing required dependency: {e.name}\n"
        "Please install: pip install -r requirements.txt"
    )

# Check platform dependencies on import (but don't fail, just warn)
try:
    _deps_ok, _deps_msg = check_platform_dependencies()
    if not _deps_ok:
        import warnings
        warnings.warn(f"Platform dependency check: {_deps_msg}", RuntimeWarning)
except Exception:
    # Silently ignore dependency check failures - actual usage will reveal real issues
    pass


class TimeTracker:
    """
    Core time tracking engine
    
    Monitors the active window and tracks time spent in each application.
    Runs in a background thread for non-blocking operation.
    """
    
    BROWSER_APPS = {
        "Google Chrome",
        "Chrome",
        "Microsoft Edge",
        "Edge",
        "Mozilla Firefox",
        "Firefox",
        "Brave Browser",
        "Brave",
        "Opera",
        "Vivaldi",
        "Chromium",
        "Safari",
    }

    def __init__(
        self,
        storage,
        check_interval: int = 2,
        checkpoint_interval: int = 10,
        config: Optional[TrackerConfig] = None,
    ):
        """
        Initialize the time tracker
        
        Args:
            storage: DataStorage instance for persisting data
            check_interval: Seconds between window checks (default: 2)
        """
        self.storage = storage
        self.check_interval = check_interval
        self.checkpoint_interval = checkpoint_interval
        self.config = config or ConfigStore().load()
        
        # Tracking state
        self.is_running = False
        self.is_paused = False
        self.tracking_thread: Optional[threading.Thread] = None
        
        # Session data
        self.session_start: Optional[datetime] = None
        self.current_app: Optional[str] = None
        self.current_app_start: Optional[datetime] = None
        self.is_idle = False
        self.last_idle_seconds: Optional[float] = None
        self.next_checkpoint_at = 0.0
        
        # Today's data: {app_name: total_seconds}
        self.today_data: Dict[str, float] = defaultdict(float)
        
        # Callbacks
        self.on_app_change: Optional[Callable] = None

    def _build_activity_label(self, app_name: str, window_title: str) -> str:
        """
        Build a user-friendly activity label.

        Includes active window context so reports can distinguish what the user
        was viewing within the same app (e.g., different browser tabs/videos).
        """
        app = (app_name or "Unknown App").strip()
        title = " ".join((window_title or "").split()).strip()

        if self.config.privacy_mode == "app_only":
            return app

        browser_names = {browser.lower() for browser in self.BROWSER_APPS}
        if (
            self.config.privacy_mode == "browser_tabs"
            and self.config.browser_tab_tracking_enabled
            and app.lower() not in browser_names
        ):
            return app

        if not title:
            return app

        ignored_titles = {
            "program manager",
            "default ime",
            "msctfime ui",
        }
        if title.lower() in ignored_titles:
            return app

        # Avoid duplicate labels like "Visual Studio Code - Visual Studio Code".
        if title.lower() == app.lower():
            return app

        # Keep labels readable in CLI tables.
        if len(title) > 80:
            title = title[:77].rstrip() + "..."

        return f"{app} | {title}"
        
    def start(self) -> bool:
        """
        Start tracking in background thread
        
        Returns:
            True if started successfully, False if already running
        """
        if self.is_running:
            return False
        
        self.is_running = True
        self.is_paused = False
        self.session_start = datetime.now()
        self.is_idle = False
        self.last_idle_seconds = None
        self.next_checkpoint_at = time.monotonic() + self.checkpoint_interval
        
        # Load today's existing data
        self.today_data = defaultdict(float, self.storage.load_today())
        
        # Start background thread
        self.tracking_thread = threading.Thread(
            target=self._tracking_loop,
            daemon=True,
            name="TracklyTrackerThread"
        )
        self.tracking_thread.start()
        
        return True
    
    def stop(self) -> Dict[str, Any]:
        """
        Stop tracking and save data
        
        Returns:
            Session summary with total time and app breakdown
        """
        if not self.is_running:
            return {"error": "Not currently tracking"}
        
        # Mark as stopped
        self.is_running = False
        
        # Save current app time
        self._commit_current_app(datetime.now())
        
        # Save to storage
        self.storage.save_today(dict(self.today_data))
        
        # Calculate session summary
        session_duration = (datetime.now() - self.session_start).total_seconds()
        
        summary = {
            "session_duration": session_duration,
            "session_start": self.session_start.isoformat(),
            "session_end": datetime.now().isoformat(),
            "apps_tracked": len(self.today_data),
            "total_tracked_time": sum(self.today_data.values()),
            "top_apps": self._get_top_apps(3)
        }
        
        # Wait for thread to finish
        if self.tracking_thread and self.tracking_thread.is_alive():
            self.tracking_thread.join(timeout=2)
        
        # Reset state
        self.session_start = None
        self.current_app = None
        self.current_app_start = None
        self.is_idle = False
        self.last_idle_seconds = None
        
        return summary
    
    def pause(self) -> bool:
        """Pause tracking (keeps running but doesn't count time)"""
        if not self.is_running or self.is_paused:
            return False
        
        # Save current app time before pausing
        if self.current_app and self.current_app_start:
            elapsed = (datetime.now() - self.current_app_start).total_seconds()
            self.today_data[self.current_app] += elapsed
            self.current_app_start = None
        
        self.is_paused = True
        return True
    
    def resume(self) -> bool:
        """Resume tracking after pause"""
        if not self.is_running or not self.is_paused:
            return False
        
        self.is_paused = False
        self.current_app_start = datetime.now()
        return True
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current tracking status
        
        Returns:
            Dictionary with tracking state and current app info
        """
        if not self.is_running:
            return {
                "is_running": False,
                "message": "Tracking is not active"
            }
        
        # Calculate session duration
        session_duration = 0
        if self.session_start:
            session_duration = (datetime.now() - self.session_start).total_seconds()
        
        # Calculate current app duration
        current_app_duration = 0
        if self.current_app and self.current_app_start and not self.is_paused:
            current_app_duration = (datetime.now() - self.current_app_start).total_seconds()
        
        return {
            "is_running": True,
            "is_paused": self.is_paused,
            "session_start": self.session_start.isoformat() if self.session_start else None,
            "session_duration": session_duration,
            "current_app": self.current_app,
            "current_app_duration": current_app_duration,
            "apps_tracked_today": len(self.today_data),
            "total_time_today": sum(self.today_data.values()) + current_app_duration
        }
    
    def get_today_summary(self) -> Dict[str, Any]:
        """Get summary of today's tracking"""
        # Include current app time
        current_data = dict(self.today_data)
        
        if self.current_app and self.current_app_start and not self.is_paused:
            elapsed = (datetime.now() - self.current_app_start).total_seconds()
            current_data[self.current_app] = current_data.get(self.current_app, 0) + elapsed
        
        total_time = sum(current_data.values())
        
        # Sort by time spent
        sorted_apps = sorted(
            current_data.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_time": total_time,
            "app_count": len(current_data),
            "apps": [
                {
                    "name": app,
                    "time": duration,
                    "percentage": (duration / total_time * 100) if total_time > 0 else 0
                }
                for app, duration in sorted_apps
            ]
        }
    
    def _tracking_loop(self):
        """Main tracking loop (runs in background thread)"""
        while self.is_running:
            try:
                if not self.is_paused:
                    self._check_active_window()
                
                # Save data periodically so CLI reports stay fresh.
                if time.monotonic() >= self.next_checkpoint_at:
                    self._save_checkpoint()
                    self.next_checkpoint_at = time.monotonic() + self.checkpoint_interval
                
                time.sleep(self.check_interval)
            
            except Exception as e:
                # Log error but keep running
                print(f"Tracking error: {e}")
                time.sleep(self.check_interval)
    
    def _check_active_window(self):
        """Check and record the currently active window"""
        try:
            now = datetime.now()
            if self._handle_idle(now):
                return

            # Get active window info (cross-platform)
            window_info = get_active_window_info()
            if not window_info:
                return
            
            app_name, window_title = window_info
            activity_label = self._build_activity_label(app_name, window_title)
            
            # Check if app changed
            if activity_label != self.current_app:
                # Save time for previous app
                self._commit_current_app(now)
                
                # Switch to new app
                self.current_app = activity_label
                self.current_app_start = now
                self.is_idle = False
                
                # Trigger callback if set
                if self.on_app_change:
                    self.on_app_change(activity_label)
        
        except Exception as e:
            # Silently handle errors to keep tracking running
            pass

    def _handle_idle(self, now: datetime) -> bool:
        """
        Pause active-app accounting when the user is idle.

        Returns True when the current loop should skip active-window tracking.
        """
        if not self.config.idle_detection_enabled:
            self.is_idle = False
            self.last_idle_seconds = None
            return False

        idle_seconds = get_idle_seconds()
        self.last_idle_seconds = idle_seconds
        if idle_seconds is None or idle_seconds < self.config.idle_threshold_seconds:
            if self.is_idle:
                self.current_app = None
                self.current_app_start = None
            self.is_idle = False
            return False

        if self.current_app and self.current_app_start:
            if self.config.count_idle_grace:
                idle_started = now - timedelta(seconds=idle_seconds)
                counted_until = idle_started + timedelta(
                    seconds=self.config.idle_threshold_seconds
                )
                self._commit_current_app(counted_until)
            else:
                self._commit_current_app(now - timedelta(seconds=idle_seconds))

        self.current_app = None
        self.current_app_start = None
        self.is_idle = True
        return True

    def _commit_current_app(self, end_time: datetime) -> None:
        """Add elapsed time for the current app up to end_time."""
        if not self.current_app or not self.current_app_start:
            return

        elapsed = (end_time - self.current_app_start).total_seconds()
        if elapsed > 0:
            self.today_data[self.current_app] += elapsed
        self.current_app_start = None
    
    def _save_checkpoint(self):
        """Save current data to storage (periodic backup)"""
        if not self.is_running:
            return
        
        # Create snapshot of current data
        checkpoint_data = dict(self.today_data)
        
        # Add current app time
        if self.current_app and self.current_app_start and not self.is_paused:
            elapsed = (datetime.now() - self.current_app_start).total_seconds()
            checkpoint_data[self.current_app] = checkpoint_data.get(self.current_app, 0) + elapsed
        
        # Save to storage
        try:
            self.storage.save_today(checkpoint_data)
        except Exception as e:
            print(f"Checkpoint save error: {e}")
    
    def _get_top_apps(self, n: int = 5) -> list:
        """Get top N apps by time spent"""
        sorted_apps = sorted(
            self.today_data.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return [
            {"app": app, "time": duration}
            for app, duration in sorted_apps[:n]
        ]
