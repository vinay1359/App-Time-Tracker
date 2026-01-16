"""
Time Tracker - Core tracking engine for Trackly

Monitors active windows and tracks application usage.
Designed to run efficiently in the background.
"""

import time
import threading
from datetime import datetime, timedelta
from typing import Dict, Optional, Callable
from collections import defaultdict

try:
    import psutil
    import win32gui
    import win32process
except ImportError as e:
    raise ImportError(
        f"Missing required dependency: {e.name}\n"
        "Please install: pip install -r requirements.txt"
    )


class TimeTracker:
    """
    Core time tracking engine
    
    Monitors the active window and tracks time spent in each application.
    Runs in a background thread for non-blocking operation.
    """
    
    def __init__(self, storage, check_interval: int = 2):
        """
        Initialize the time tracker
        
        Args:
            storage: DataStorage instance for persisting data
            check_interval: Seconds between window checks (default: 2)
        """
        self.storage = storage
        self.check_interval = check_interval
        
        # Tracking state
        self.is_running = False
        self.is_paused = False
        self.tracking_thread: Optional[threading.Thread] = None
        
        # Session data
        self.session_start: Optional[datetime] = None
        self.current_app: Optional[str] = None
        self.current_app_start: Optional[datetime] = None
        
        # Today's data: {app_name: total_seconds}
        self.today_data: Dict[str, float] = defaultdict(float)
        
        # Callbacks
        self.on_app_change: Optional[Callable] = None
        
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
        
        # Load today's existing data
        self.today_data = self.storage.load_today()
        
        # Start background thread
        self.tracking_thread = threading.Thread(
            target=self._tracking_loop,
            daemon=True,
            name="TracklyTrackerThread"
        )
        self.tracking_thread.start()
        
        return True
    
    def stop(self) -> Dict[str, any]:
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
        if self.current_app and self.current_app_start:
            elapsed = (datetime.now() - self.current_app_start).total_seconds()
            self.today_data[self.current_app] += elapsed
        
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
    
    def get_status(self) -> Dict[str, any]:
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
    
    def get_today_summary(self) -> Dict[str, any]:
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
                
                # Save data periodically (every 30 seconds)
                if int(time.time()) % 30 == 0:
                    self._save_checkpoint()
                
                time.sleep(self.check_interval)
            
            except Exception as e:
                # Log error but keep running
                print(f"Tracking error: {e}")
                time.sleep(self.check_interval)
    
    def _check_active_window(self):
        """Check and record the currently active window"""
        try:
            # Get active window
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return
            
            # Get process ID
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            
            # Get process name
            try:
                process = psutil.Process(pid)
                app_name = process.name()
                
                # Clean up app name (remove .exe)
                if app_name.endswith('.exe'):
                    app_name = app_name[:-4]
                
                # Capitalize first letter
                app_name = app_name.capitalize()
                
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                return
            
            # Check if app changed
            if app_name != self.current_app:
                # Save time for previous app
                if self.current_app and self.current_app_start:
                    elapsed = (datetime.now() - self.current_app_start).total_seconds()
                    self.today_data[self.current_app] += elapsed
                
                # Switch to new app
                self.current_app = app_name
                self.current_app_start = datetime.now()
                
                # Trigger callback if set
                if self.on_app_change:
                    self.on_app_change(app_name)
        
        except Exception as e:
            # Silently handle errors to keep tracking running
            pass
    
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
