import psutil
import pygetwindow as gw
import win32gui, win32process
import time
import keyboard
from threading import Thread, Lock
import os
from pathlib import Path
import json
from datetime import datetime

class DataManager:
    """Handles saving and loading of time tracking data with local storage architecture"""
    
    # App categories for classification
    DEVELOPMENT_APPS = ["code", "visual studio", "rider", "pycharm", "webstorm", "android studio", 
                        "eclipse", "intellij", "sublime", "atom", "notepad++", "terminal", "powershell",
                        "cmd", "git", "sourcetree", "github", "postman", "insomnia"]
    PRODUCTIVITY_APPS = ["word", "excel", "powerpoint", "onenote", "notion", "obsidian", "todoist",
                         "trello", "asana", "monday", "outlook", "thunderbird", "evernote", "roam"]
    BROWSER_APPS = ["chrome", "firefox", "edge", "safari", "opera", "brave", "vivaldi"]
    COMMUNICATION_APPS = ["discord", "slack", "teams", "zoom", "skype", "telegram", "whatsapp", 
                          "messenger", "signal"]
    ENTERTAINMENT_APPS = ["spotify", "netflix", "youtube", "vlc", "media player", "plex", "twitch",
                          "prime video", "disney"]
    GAMING_APPS = ["steam", "epic games", "origin", "battle.net", "gog", "uplay"]
    
    def __init__(self):
        # Use LocalAppData for Windows - same location as WPF LocalStorageService
        local_app_data = os.environ.get('LOCALAPPDATA', os.path.expanduser('~'))
        self.data_dir = Path(local_app_data) / "TimeTracker" / "daily"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Legacy location for backward compatibility
        self.legacy_dir = Path.home() / "TimeTracker"
        
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.timeline_entries = []
        self.last_timeline_update = None
        
    def get_category(self, app_name):
        """Categorize an app based on its name"""
        name_lower = app_name.lower()
        
        for dev_app in self.DEVELOPMENT_APPS:
            if dev_app in name_lower:
                return "Development"
        for prod_app in self.PRODUCTIVITY_APPS:
            if prod_app in name_lower:
                return "Productivity"
        for browser in self.BROWSER_APPS:
            if browser in name_lower:
                return "Browser"
        for comm_app in self.COMMUNICATION_APPS:
            if comm_app in name_lower:
                return "Communication"
        for ent_app in self.ENTERTAINMENT_APPS:
            if ent_app in name_lower:
                return "Entertainment"
        for game_app in self.GAMING_APPS:
            if game_app in name_lower:
                return "Gaming"
        return "Other"
        
    def get_data_file_path(self, date_str=None):
        """Get the path to the data file for a specific date"""
        date = date_str or self.current_date
        return self.data_dir / f"{date}.json"
    
    def load_data(self, date_str=None):
        """Load tracking data from file for a specific date"""
        try:
            data_file = self.get_data_file_path(date_str)
            if data_file.exists():
                with open(data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return None
        except Exception as e:
            print(f"Error loading data: {e}")
            return None
    
    def save_data(self, data, date_str=None):
        """Save tracking data to file for a specific date"""
        try:
            data_file = self.get_data_file_path(date_str)
            with open(data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving data: {e}")
    
    def get_today_data(self):
        """Get today's tracking data, converting to dict format for tracker"""
        data = self.load_data()
        if data and "Apps" in data:
            # Convert from new format to tracker dict format
            app_times = {}
            for app in data["Apps"]:
                app_times[app["ProcessName"]] = app["TimeSpentSeconds"]
            self.timeline_entries = data.get("Timeline", [])
            return app_times
        return {}
    
    def save_today_data(self, app_times, current_app=None, current_window=None):
        """Save today's tracking data in the new unified format"""
        try:
            # Load existing data to preserve timeline
            existing_data = self.load_data() or {}
            
            # Build the new format
            apps = []
            total_time = 0
            
            for app_name, time_seconds in app_times.items():
                category = self.get_category(app_name)
                apps.append({
                    "ProcessName": app_name,
                    "TimeSpentSeconds": time_seconds,
                    "Category": category,
                    "LastActiveTime": datetime.now().isoformat()
                })
                total_time += time_seconds
            
            # Add to timeline if current app changed
            now = datetime.now()
            if current_app and (not self.last_timeline_update or 
                               (now - self.last_timeline_update).seconds >= 30):
                timeline = existing_data.get("Timeline", [])
                
                # Check if we should update the last entry or create new
                if timeline and timeline[-1].get("ProcessName") == current_app:
                    # Update end time of existing entry
                    timeline[-1]["EndTime"] = now.isoformat()
                else:
                    # Create new timeline entry
                    timeline.append({
                        "StartTime": now.isoformat(),
                        "EndTime": now.isoformat(),
                        "ProcessName": current_app,
                        "WindowTitle": current_window or "",
                        "Category": self.get_category(current_app)
                    })
                    
                    # Keep only last 500 entries
                    if len(timeline) > 500:
                        timeline = timeline[-500:]
                
                self.last_timeline_update = now
                existing_data["Timeline"] = timeline
            
            # Build final data structure
            data = {
                "Date": datetime.now().date().isoformat(),  # ISO format for date
                "TotalTimeTracked": total_time,
                "TotalTimeSeconds": total_time,  # Alias for compatibility
                "Apps": apps,
                "Timeline": existing_data.get("Timeline", []),
                "TimelineEntries": existing_data.get("Timeline", []),  # Alias for compatibility
                "LastUpdated": datetime.now().isoformat()
            }
            
            self.save_data(data)
            
            # Also save in legacy format for backward compatibility
            self._save_legacy_format(app_times)
            
        except Exception as e:
            print(f"Error saving today data: {e}")
    
    def _save_legacy_format(self, app_times):
        """Save in the old format for backward compatibility"""
        try:
            self.legacy_dir.mkdir(exist_ok=True)
            legacy_file = self.legacy_dir / "tracking_data.json"
            
            # Load existing legacy data
            legacy_data = {}
            if legacy_file.exists():
                with open(legacy_file, 'r') as f:
                    legacy_data = json.load(f)
            
            # Update with today's data
            legacy_data[self.current_date] = app_times
            
            with open(legacy_file, 'w') as f:
                json.dump(legacy_data, f, indent=2)
        except Exception as e:
            print(f"Error saving legacy data: {e}")
    
    def get_date_data(self, date_str):
        """Get tracking data for specific date"""
        return self.load_data(date_str)
    
    def get_all_dates(self):
        """Get all dates with tracking data"""
        dates = []
        try:
            for file in self.data_dir.glob("*.json"):
                date_str = file.stem
                if len(date_str) == 10:  # YYYY-MM-DD format
                    dates.append(date_str)
        except Exception as e:
            print(f"Error getting dates: {e}")
        return sorted(dates, reverse=True)

    def get_goals(self):
        """Load goals from file"""
        try:
            goals_file = self.data_dir.parent / "goals.json"
            if goals_file.exists():
                with open(goals_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {"daily_goals": [], "app_limits": []}
        except Exception as e:
            print(f"Error loading goals: {e}")
            return {"daily_goals": [], "app_limits": []}

    def save_goals(self, goals_data):
        """Save goals to file"""
        try:
            goals_file = self.data_dir.parent / "goals.json"
            with open(goals_file, 'w', encoding='utf-8') as f:
                json.dump(goals_data, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving goals: {e}")
            return False


class BackendTracker:
    """Backend tracker for monitoring application usage - CLI optimized"""

    def __init__(self, console_mode=True):
        """
        Initialize the tracker
        
        Args:
            console_mode: Always True for CLI version (kept for compatibility)
        """
        self.console_mode = console_mode
        self.data_manager = DataManager()
        self.app_times = self.data_manager.get_today_data()  # Load today's data
        self.lock = Lock()
        self.tracking = False  # Tracking state
        self.paused = False    # Pause state
        self.current_app = ""
        self.current_window = ""
        self.last_process = None
        self.last_time = time.time()
        self.private_browsing_active = False
        
        # Auto-save interval (30 seconds)
        self.auto_save_interval = 30
        self.last_save_time = time.time()

    def auto_save(self):
        """Auto-save current data if enough time has passed"""
        current_time = time.time()
        if current_time - self.last_save_time >= self.auto_save_interval:
            with self.lock:
                self.data_manager.save_today_data(
                    self.app_times,
                    self.current_app,
                    self.current_window
                )
            self.last_save_time = current_time

    def get_pid_from_active_window(self):
        try:
            hwnd = win32gui.GetForegroundWindow()
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            return pid
        except:
            return None

    def get_app_name_from_pid(self, pid):
        try:
            return psutil.Process(pid).name()
        except psutil.NoSuchProcess:
            return "Process not found"
        except Exception as e:
            return f"Error: {e}"

    def is_private_browsing(self, window_title):
        private_indicators = [
            "InPrivate", "Incognito", "Private Browsing", "Private Window"
        ]
        return any(indicator.lower() in window_title.lower() for indicator in private_indicators)

    def listen_for_shortcuts(self):
        """Listen for keyboard shortcuts to control tracking"""
        def on_stop_shortcut():
            self.tracking = False
            print("⏹️  Tracking stopped via keyboard shortcut")

        def on_pause_shortcut():
            self.paused = not self.paused
            status = "⏸️  paused" if self.paused else "▶️  resumed"
            print(f"Tracking {status} via keyboard shortcut")

        try:
            keyboard.add_hotkey('ctrl+shift+q', on_stop_shortcut)
            keyboard.add_hotkey('ctrl+p', on_pause_shortcut)
            keyboard.add_hotkey('ctrl+r', on_pause_shortcut)
            keyboard.wait()
        except:
            pass

    def track_active_window(self):
        """Main tracking loop - monitors active window and tracks time"""
        print("🚀 Starting window tracking...")
        try:
            while self.tracking:
                current_time = time.time()

                if self.paused:
                    self.last_time = current_time
                    time.sleep(1)
                    continue

                try:
                    active_window = gw.getActiveWindow()
                    if active_window:
                        active_window_title = active_window.title
                    else:
                        active_window_title = "Unknown Window"
                except Exception as e:
                    print(f"Error getting active window: {e}")
                    active_window_title = "Unknown Window"

                if self.is_private_browsing(active_window_title):
                    if not self.private_browsing_active:
                        self.paused = True
                        print("🔒 Tracking paused - Private browsing detected")
                        self.private_browsing_active = True
                        continue
                else:
                    if self.private_browsing_active:
                        self.paused = False
                        print("🔓 Tracking resumed - Private browsing ended")
                        self.private_browsing_active = False

                pid = self.get_pid_from_active_window()
                if not pid:
                    time.sleep(1)
                    continue

                current_process = self.get_app_name_from_pid(pid)
                
                # Debug output
                if current_process and current_process != self.last_process:
                    print(f"App changed: {current_process} - {active_window_title}")

                if self.last_process:
                    elapsed_time = current_time - self.last_time
                    with self.lock:
                        if self.last_process not in self.app_times:
                            self.app_times[self.last_process] = 0
                        self.app_times[self.last_process] += elapsed_time

                if current_process != self.last_process:
                    self.current_app = current_process
                    self.current_window = active_window_title
                    # Save data when app changes (with timeline update)
                    with self.lock:
                        self.data_manager.save_today_data(
                            self.app_times, 
                            current_process, 
                            active_window_title
                        )

                self.last_process = current_process
                self.last_time = current_time
                
                # Periodic auto-save
                self.auto_save()

                time.sleep(1)
        except Exception as e:
            print(f"Tracking error: {e}")

    def start_tracking(self):
        """Start the tracking process"""
        if self.tracking:
            print("⚠️  Tracking is already running")
            return
        
        self.tracking = True
        self.paused = False
        
        self.shortcut_thread = Thread(target=self.listen_for_shortcuts, daemon=True)
        self.shortcut_thread.start()

        self.tracking_thread = Thread(target=self.track_active_window, daemon=True)
        self.tracking_thread.start()

        print("✅ Time tracking started")
        print("   [Ctrl+P] Pause/Resume")
        print("   [Ctrl+Shift+Q] Stop")

    def toggle_pause(self):
        """Toggle pause state"""
        self.paused = not self.paused
        status = "⏸️  paused" if self.paused else "▶️  resumed"
        print(f"Tracking {status}")

    def stop(self):
        """Stop tracking and save final data"""
        if not self.tracking:
            return
        
        self.tracking = False
        with self.lock:
            if self.last_process and not self.paused:
                elapsed_time = time.time() - self.last_time
                if self.last_process not in self.app_times:
                    self.app_times[self.last_process] = 0
                self.app_times[self.last_process] += elapsed_time
            # Final save with current app/window
            self.data_manager.save_today_data(
                self.app_times, 
                self.current_app, 
                self.current_window
            )
        print("⏹️  Tracking stopped")
