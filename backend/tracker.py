"""
Time Tracker - Core tracking engine for Trackly

Monitors active windows and tracks application usage.
Designed to run efficiently in the background.
"""

import threading
import time
from datetime import date, datetime, timedelta
from dataclasses import dataclass
from typing import Dict, Optional, Callable, Any
from collections import defaultdict, deque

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


@dataclass
class _ActivitySlice:
    day: date
    app: str
    start: float
    end: float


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
        self.last_error: Optional[str] = None
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._days: Dict[date, Dict[str, float]] = {}
        self._dirty_days: set[date] = set()
        self._recent: deque[_ActivitySlice] = deque()
        self._session_totals: Dict[str, float] = defaultdict(float)
        self._last_sample: Optional[float] = None
        self._app_started: Optional[float] = None
        self._session_started: Optional[float] = None

    def _build_activity_label(self, app_name: str, window_title: str) -> str:
        """
        Build a user-friendly activity label.

        Includes active window context so reports can distinguish what the user
        was viewing within the same app (e.g., different browser tabs/videos).
        """
        app = (app_name or "Unknown App").strip()
        title = " ".join((window_title or "").split()).strip()

        if self.config.privacy_mode not in {"browser_tabs", "titles"}:
            return app

        browser_names = {browser.lower() for browser in self.BROWSER_APPS}
        if (
            self.config.privacy_mode == "browser_tabs"
            and (
                not self.config.browser_tab_tracking_enabled
                or app.lower() not in browser_names
            )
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
        with self._lock:
            if self.is_running:
                return False
            if self._dirty_days:
                self._save_days()
            self._days.clear()
            self._recent.clear()
            self._session_totals.clear()
            self.session_start = datetime.now()
            self._select_day(self.session_start.date())
            self._session_started = time.monotonic()
            self._last_sample = self._session_started
            self.next_checkpoint_at = self._session_started + self.checkpoint_interval
            self.is_paused = self.is_idle = False
            self.current_app = self.current_app_start = self._app_started = None
            self.last_idle_seconds = None
            self.last_error = None
            self._stop_event.clear()
            self.is_running = True
            self.tracking_thread = threading.Thread(
                target=self._tracking_loop, daemon=True, name="TracklyTrackerThread"
            )
            self.tracking_thread.start()
        return True
    
    def stop(self) -> Dict[str, Any]:
        self._stop_event.set()
        worker = self.tracking_thread
        if worker and worker is not threading.current_thread() and worker.is_alive():
            worker.join()
        with self._lock:
            if not self.is_running and not self._dirty_days:
                return {"error": "Not currently tracking"}
            now, monotonic = datetime.now(), time.monotonic()
            record_error = None
            try:
                if self.is_running:
                    self._record_elapsed(now, monotonic)
            except Exception as exc:
                record_error = exc
            finally:
                self.is_running = False
                self.current_app = self.current_app_start = self._app_started = None
            self._save_days()
            if record_error is not None:
                self.last_error = f"Could not finish tracking: {record_error}"
                raise RuntimeError(self.last_error) from record_error
            return {
                "session_duration": max(0, monotonic - self._session_started),
                "session_start": self.session_start.isoformat(),
                "session_end": now.isoformat(),
                "apps_tracked": len(self._session_totals),
                "total_tracked_time": sum(self._session_totals.values()),
                "top_apps": [
                    {"app": app, "time": seconds}
                    for app, seconds in sorted(
                        self._session_totals.items(), key=lambda item: item[1], reverse=True
                    )[:3]
                ],
            }
    
    def pause(self) -> bool:
        """Pause tracking (keeps running but doesn't count time)"""
        with self._lock:
            if not self.is_running or self.is_paused:
                return False
            self._record_elapsed(datetime.now(), time.monotonic())
            self.is_paused = True
            self.current_app = self.current_app_start = self._app_started = None
            return True
    
    def resume(self) -> bool:
        """Resume tracking after pause"""
        with self._lock:
            if not self.is_running or not self.is_paused:
                return False
            self.is_paused = False
            self._last_sample = time.monotonic()
            return True
    
    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            if not self.is_running:
                return {
                    "is_running": False, "message": "Tracking is not active",
                    "last_error": self.last_error,
                }
            now = time.monotonic()
            return {
                "is_running": True,
                "is_paused": self.is_paused,
                "session_start": self.session_start.isoformat(),
                "session_duration": max(0, now - self._session_started),
                "current_app": self.current_app,
                "current_app_duration": max(0, now - self._app_started) if self._app_started is not None else 0,
                "apps_tracked_today": len(self.today_data),
                "total_time_today": self.get_today_summary()["total_time"],
                "last_error": self.last_error,
            }
    
    def get_today_summary(self) -> Dict[str, Any]:
        """Get summary of today's tracking"""
        with self._lock:
            if self.is_running:
                self._record_elapsed(datetime.now(), time.monotonic())
            current_data = dict(self.today_data)
            total = sum(current_data.values())
            return {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "total_time": total,
                "app_count": len(current_data),
                "apps": [
                    {"name": app, "time": seconds, "percentage": seconds / total * 100 if total else 0}
                    for app, seconds in sorted(current_data.items(), key=lambda item: item[1], reverse=True)
                ],
            }
    
    def _tracking_loop(self):
        """Main tracking loop (runs in background thread)"""
        while not self._stop_event.is_set():
            try:
                if not self.is_paused:
                    self._check_active_window()
                if time.monotonic() >= self.next_checkpoint_at:
                    self._save_checkpoint()
                    self.next_checkpoint_at = time.monotonic() + self.checkpoint_interval
            except Exception as exc:
                self.last_error = str(exc)
            self._stop_event.wait(self.check_interval)
    
    def _check_active_window(self):
        """Check and record the currently active window"""
        with self._lock:
            if not self.is_running or self.is_paused or self._stop_event.is_set():
                return
            now = datetime.now()
            monotonic = time.monotonic()
            self._record_elapsed(now, monotonic)
            idle = get_idle_seconds() if self.config.idle_detection_enabled else None
            self.last_idle_seconds = idle
            self.is_idle = idle is not None and idle >= self.config.idle_threshold_seconds
            if self.is_idle:
                cutoff = monotonic - idle
                if self.config.count_idle_grace:
                    cutoff += self.config.idle_threshold_seconds
                self._retract_idle(cutoff)
                self.current_app = self.current_app_start = self._app_started = None
                return
            window_info = get_active_window_info()
            label = self._build_activity_label(*window_info) if window_info else None
            if label != self.current_app:
                self.current_app = label
                self.current_app_start = now if label else None
                self._app_started = monotonic if label else None
                if self.on_app_change:
                    self.on_app_change(label)
            oldest = monotonic - self.config.idle_threshold_seconds - self.check_interval
            while self._recent and self._recent[0].end < oldest:
                self._recent.popleft()

    def _select_day(self, day: date):
        if day not in self._days:
            saved = self.storage.load_date(day.isoformat())
            self._days[day] = defaultdict(float, {
                app: info["time"] for app, info in (saved or {}).get("apps", {}).items()
            })
        self.today_data = self._days[day]

    def _record_elapsed(self, now: datetime, monotonic: float):
        previous = self._last_sample
        self._last_sample = monotonic
        self._select_day(now.date())
        if previous is None or not self.current_app or self.is_paused:
            return
        elapsed = monotonic - previous
        # Unobserved gaps can be suspend time, not evidence of active work.
        if elapsed <= 0 or elapsed > max(10, self.check_interval * 3):
            return
        start = now - timedelta(seconds=elapsed)
        cursor = previous
        while start < now:
            end = min(now, datetime.combine(start.date() + timedelta(days=1), datetime.min.time()))
            seconds = (end - start).total_seconds()
            day = start.date()
            self._select_day(day)
            self._days[day][self.current_app] += seconds
            self._session_totals[self.current_app] += seconds
            self._dirty_days.add(day)
            self._recent.append(_ActivitySlice(day, self.current_app, cursor, cursor + seconds))
            cursor += seconds
            start = end
        self._select_day(now.date())

    def _retract_idle(self, cutoff: float):
        while self._recent and self._recent[-1].end > cutoff:
            activity = self._recent.pop()
            removed = activity.end - max(cutoff, activity.start)
            totals = self._days[activity.day]
            totals[activity.app] = max(0, totals[activity.app] - removed)
            self._session_totals[activity.app] = max(0, self._session_totals[activity.app] - removed)
            if not totals[activity.app]:
                del totals[activity.app]
            if not self._session_totals[activity.app]:
                del self._session_totals[activity.app]
            self._dirty_days.add(activity.day)
            if cutoff > activity.start:
                activity.end = cutoff
                self._recent.append(activity)

    def _save_days(self):
        for day in sorted(self._dirty_days):
            if not self.storage.save_date(day.isoformat(), dict(self._days[day])):
                self.last_error = f"Could not save tracking data for {day.isoformat()}"
                raise RuntimeError(self.last_error)
            self._dirty_days.remove(day)
        self.last_error = None
        retained = {activity.day for activity in self._recent}
        retained.add(datetime.now().date())
        for day in list(self._days):
            if day not in retained:
                del self._days[day]
    
    def _save_checkpoint(self):
        """Save current data to storage (periodic backup)"""
        with self._lock:
            if not self.is_running or self._stop_event.is_set():
                return
            self._record_elapsed(datetime.now(), time.monotonic())
            self._save_days()
