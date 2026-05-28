"""
Command Handlers for Trackly
Implements all CLI commands with clean, professional output
"""

import sys
import platform
import subprocess
import re
from datetime import datetime
from typing import Optional
from rich import box
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.prompt import Confirm

# Configure console with UTF-8 encoding for Windows
if platform.system() == 'Windows':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

from .formatters import (
    format_duration, create_app_table, create_summary_panel,
    print_success, print_error, print_warning, print_info
)
from .banner import show_banner, VERSION
from backend.config import ConfigStore

console = Console(legacy_windows=False, highlight=False)


HELP_TOPICS = {
    "start": {
        "usage": "trackly start",
        "summary": "Start background tracking.",
        "details": [
            "Starts a detached Trackly process and begins recording active application time.",
            "Tracking continues after the terminal closes. Use trackly stop to end it.",
        ],
        "examples": ["trackly start"],
    },
    "stop": {
        "usage": "trackly stop",
        "summary": "Stop background tracking.",
        "details": [
            "Stops the running tracker process and saves the latest totals.",
            "The command prints a short session summary after the process stops.",
        ],
        "examples": ["trackly stop"],
    },
    "status": {
        "usage": "trackly status",
        "summary": "Show whether tracking is running.",
        "details": [
            "Shows process status, uptime, CPU, memory, and today's tracked time.",
        ],
        "examples": ["trackly status"],
    },
    "today": {
        "usage": "trackly today",
        "summary": "Show today's app usage.",
        "details": [
            "Displays total tracked time and an app-by-app breakdown for the current day.",
        ],
        "examples": ["trackly today"],
    },
    "history": {
        "usage": "trackly history [YYYY-MM-DD]",
        "summary": "List tracked dates or inspect one day.",
        "details": [
            "Without a date, lists recent days that have tracking data.",
            "With a date, shows the app breakdown for that day.",
        ],
        "examples": ["trackly history", "trackly history 2026-05-28"],
    },
    "summary": {
        "usage": "trackly summary",
        "summary": "Show all-time usage by app.",
        "details": [
            "Aggregates all saved days and ranks applications by total tracked time.",
        ],
        "examples": ["trackly summary"],
    },
    "export": {
        "usage": "trackly export [FILE.json] | trackly export --csv [FILE.csv]",
        "summary": "Export your local data.",
        "details": [
            "JSON keeps Trackly's full data shape.",
            "CSV is better for spreadsheets and simple analysis.",
        ],
        "examples": ["trackly export", "trackly export backup.json", "trackly export --csv report.csv"],
    },
    "import-csv": {
        "usage": "trackly import-csv FILE.csv",
        "summary": "Import Trackly CSV rows.",
        "details": [
            "Merges rows into existing daily totals. CSV must include date, app, and seconds columns.",
        ],
        "examples": ["trackly import-csv report.csv"],
    },
    "privacy": {
        "usage": "trackly privacy [app-only|browser-tabs|titles]",
        "summary": "Choose how much window context is stored.",
        "details": [
            "app-only stores only application names and is the default.",
            "browser-tabs stores titles only for known browsers.",
            "titles stores all active window titles and should be used only when you want that detail.",
        ],
        "examples": ["trackly privacy", "trackly privacy app-only", "trackly privacy browser-tabs"],
    },
    "idle": {
        "usage": "trackly idle [on|off|threshold DURATION]",
        "summary": "Configure idle-time exclusion.",
        "details": [
            "Idle detection prevents time away from the keyboard from inflating app totals.",
            "Durations can use s, m, or h, such as 45s, 10m, or 1h.",
        ],
        "examples": ["trackly idle", "trackly idle on", "trackly idle threshold 10m"],
    },
    "adjust": {
        "usage": "trackly adjust APP DURATION [YYYY-MM-DD]",
        "summary": "Manually add or remove time.",
        "details": [
            "Use this when automatic tracking missed time or counted too much.",
            "Positive durations add time. Negative durations subtract time.",
        ],
        "examples": ['trackly adjust "Visual Studio Code" 30m', 'trackly adjust "Google Chrome" -15m 2026-05-28'],
    },
    "clear": {
        "usage": "trackly clear",
        "summary": "Delete all local tracking history.",
        "details": [
            "Requires two confirmations because the operation cannot be undone.",
        ],
        "examples": ["trackly clear"],
    },
    "sysinfo": {
        "usage": "trackly sysinfo",
        "summary": "Show platform and storage diagnostics.",
        "details": [
            "Useful when checking whether Windows or Linux dependencies are available.",
        ],
        "examples": ["trackly sysinfo"],
    },
    "help": {
        "usage": "trackly help [COMMAND]",
        "summary": "Show command help.",
        "details": [
            "Use trackly help for the overview, or trackly help COMMAND for focused help.",
        ],
        "examples": ["trackly help", "trackly help privacy"],
    },
    "version": {
        "usage": "trackly version",
        "summary": "Show the installed Trackly version.",
        "details": ["Useful when reporting bugs or confirming an upgrade."],
        "examples": ["trackly version"],
    },
}


HELP_GROUPS = [
    ("Daily workflow", ["start", "stop", "status", "today"]),
    ("Reports", ["history", "summary"]),
    ("Data", ["export", "import-csv", "adjust", "clear"]),
    ("Settings", ["privacy", "idle", "sysinfo", "version"]),
]


class CommandHandler:
    """Handles all CLI commands for Trackly"""
    
    def __init__(self, tracker, storage, process_mgr):
        """
        Initialize command handler
        
        Args:
            tracker: TimeTracker instance
            storage: DataStorage instance
            process_mgr: ProcessManager instance
        """
        self.tracker = tracker
        self.storage = storage
        self.process_mgr = process_mgr
        self.config_store = ConfigStore()
    
    def start(self):
        """Start tracking in background"""
        show_banner()
        
        # Check if already running
        if self.process_mgr.is_running():
            print_warning("Tracking is already running!")
            
            # Show current status
            info = self.process_mgr.get_process_info()
            if info:
                console.print(f"[dim]Running for: {format_duration(info['uptime_seconds'])}[/dim]")
                console.print(f"[dim]PID: {info['pid']}[/dim]\n")
            
            console.print("[cyan]Run 'trackly status' to see details[/cyan]")
            console.print("[cyan]Run 'trackly stop' to stop tracking[/cyan]\n")
            return
        
        # Spawn detached background process
        import os
        import platform
        from pathlib import Path
        
        # Resolve daemon script next to trackly.py (works for editable and site-packages installs)
        import importlib.util

        spec = importlib.util.find_spec("trackly")
        if not spec or not getattr(spec, "origin", None):
            print_error("Could not locate the trackly package to find trackly_daemon.py")
            return
        daemon_script = Path(spec.origin).resolve().parent / "trackly_daemon.py"
        if not daemon_script.is_file():
            print_error(f"trackly_daemon.py not found at {daemon_script}")
            console.print("[dim]Reinstall with: pip install -e .[/dim]\n")
            return

        # Spawn detached process (cross-platform)
        try:
            system = platform.system().lower()
            
            if system == 'windows':
                # Windows: Use pythonw to run without console window
                python_exe = sys.executable.replace("python.exe", "pythonw.exe")
                if not os.path.exists(python_exe):
                    python_exe = sys.executable
                
                # Start detached process
                CREATE_NEW_PROCESS_GROUP = 0x00000200
                DETACHED_PROCESS = 0x00000008
                
                subprocess.Popen(
                    [python_exe, str(daemon_script)],
                    creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                    close_fds=True
                )
            else:
                # Linux/Unix: Use nohup and background process
                subprocess.Popen(
                    [sys.executable, str(daemon_script)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                    start_new_session=True,  # Detach from parent session
                    close_fds=True
                )
            
            # Wait for daemon to write PID (Windows may need a moment for pythonw)
            import time

            started = False
            for _ in range(15):
                time.sleep(0.2)
                if self.process_mgr.is_running():
                    started = True
                    break
            if not started:
                print_error("Failed to start tracking daemon")
                console.print(
                    "[dim]Tip: run [green]python[/green] with the full path to "
                    "[green]trackly_daemon.py[/green] to see the error.[/dim]\n"
                )
                return
            
            print_success("Tracking started in background")
            
            console.print("[cyan bold]Background tracking is on[/cyan bold]")
            console.print("  Runs after this terminal closes")
            console.print("  Stores data locally on this machine")
            console.print("  Uses app-only tracking by default\n")
            
            console.print("[cyan]Commands:[/cyan]")
            console.print("  [green]trackly status[/green]  - Check tracking status")
            console.print("  [green]trackly today[/green]   - View today's summary")
            console.print("  [green]trackly stop[/green]    - Stop tracking\n")
            
            # Show PID
            pid = self.process_mgr.get_running_pid()
            if pid:
                console.print(f"[dim]Background process PID: {pid}[/dim]\n")
        
        except Exception as e:
            print_error(f"Failed to start background process: {e}")
            console.print("[dim]Try running: python trackly_daemon.py[/dim]\n")
    
    def stop(self):
        """Stop tracking"""
        # Check if daemon is running
        if not self.process_mgr.is_running():
            print_warning("Tracking is not currently active")
            console.print("[dim]Run 'trackly start' to begin tracking[/dim]\n")
            return
        
        # Get process info before stopping
        proc_info = self.process_mgr.get_process_info()
        uptime = proc_info.get("uptime_seconds", 0) if proc_info else 0
        
        # Load today's data before stopping
        today_data = self.storage.load_today()
        total_tracked = sum(today_data.values()) if today_data else 0
        apps_count = len(today_data) if today_data else 0
        
        # Stop the daemon process
        success = self.process_mgr.stop_running_process()
        
        if not success:
            print_error("Failed to stop tracking process")
            return
        
        print_success("Tracking stopped")
        
        # Show session summary
        console.print("[cyan bold]Session Summary:[/cyan bold]\n")
        
        console.print(f"  Session Duration: [green]{format_duration(uptime)}[/green]")
        console.print(f"  Time Tracked: [green]{format_duration(total_tracked)}[/green]")
        console.print(f"  Applications: [yellow]{apps_count}[/yellow]\n")
        
        # Show top apps
        if today_data:
            sorted_apps = sorted(today_data.items(), key=lambda x: x[1], reverse=True)
            console.print("[cyan]Top Applications:[/cyan]")
            for i, (app_name, app_time) in enumerate(sorted_apps[:3], 1):
                console.print(f"  {i}. {app_name} - {format_duration(app_time)}")
            console.print()
        
        console.print("[dim]Data saved to local storage[/dim]\n")
    
    def status(self):
        """Show current tracking status"""
        # Check if daemon process is running
        proc_info = self.process_mgr.get_process_info()
        is_daemon_running = self.process_mgr.is_running()
        
        if is_daemon_running and proc_info:
            # Daemon is running - show its status
            console.print()
            
            # Create status text
            from rich.text import Text
            status_text = Text()
            status_text.append("TRACKING ACTIVE\n\n", style="green bold")
            
            # Session info
            uptime = proc_info.get("uptime_seconds", 0)
            status_text.append("Session: ", style="bold")
            status_text.append(f"{format_duration(uptime)}\n", style="cyan")
            
            # Load today's data to show current app
            today_data = self.storage.load_today()
            if today_data:
                total_time = sum(today_data.values())
                app_count = len(today_data)
                
                status_text.append("Today: ", style="bold")
                status_text.append(f"{format_duration(total_time)} ", style="green")
                status_text.append(f"across {app_count} apps", style="dim")
            
            panel = Panel(
                status_text,
                title="Tracking Status",
                border_style="green",
                box=box.ASCII,
                padding=(1, 2)
            )
            console.print(panel)
            
            # Show process info
            console.print(f"\n[dim]Process ID: {proc_info['pid']}[/dim]")
            console.print(f"[dim]CPU: {proc_info['cpu_percent']:.1f}% | Memory: {proc_info['memory_mb']:.1f} MB[/dim]\n")
            
            # Show helpful commands
            console.print("[cyan]Commands:[/cyan]")
            console.print("  [green]trackly today[/green]   - View today's summary")
            console.print("  [green]trackly stop[/green]    - Stop tracking\n")
        else:
            # Not running
            console.print()
            from rich.text import Text
            text = Text("Tracking is not active", style="yellow")
            panel = Panel(text, title="Status", border_style="yellow", box=box.ASCII)
            console.print(panel)
            console.print("\n[cyan]Run 'trackly start' to begin tracking[/cyan]\n")
    
    def today(self):
        """Show today's summary"""
        # Load today's data from storage
        today_data = self.storage.load_today()
        
        console.print()
        
        if not today_data:
            print_info("No tracking data for today yet")
            console.print("[dim]Run 'trackly start' to begin tracking[/dim]\n")
            return
        
        # Calculate totals
        total_time = sum(today_data.values())
        app_count = len(today_data)
        
        # Create summary
        from datetime import datetime
        summary = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "total_time": total_time,
            "app_count": app_count
        }
        
        # Show summary panel
        panel = create_summary_panel(summary)
        console.print(panel)
        
        # Create apps list with percentages
        apps = [
            {
                "name": app,
                "time": time_spent,
                "percentage": (time_spent / total_time * 100) if total_time > 0 else 0
            }
            for app, time_spent in today_data.items()
        ]
        
        # Sort by time
        apps.sort(key=lambda x: x["time"], reverse=True)
        
        # Create and display table
        table = create_app_table(apps, title="Today's Activity")
        console.print()
        console.print(table)
        console.print()
    
    def history(self, date: Optional[str] = None):
        """Show historical data"""
        if date:
            # Validate date format (YYYY-MM-DD) to prevent injection
            import re
            if not re.match(r'^\d{4}-\d{2}-\d{2}$', date):
                print_error(f"Invalid date format: {date}")
                console.print("[dim]Expected format: YYYY-MM-DD (e.g., 2026-01-15)[/dim]\n")
                return
            
            # Verify it's a valid date
            try:
                from datetime import datetime
                datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                print_error(f"Invalid date: {date}")
                console.print("[dim]Please provide a valid date[/dim]\n")
                return
            
            # Show specific date
            data = self.storage.load_date(date)
            
            if not data:
                print_error(f"No data found for {date}")
                console.print("[dim]Available dates:[/dim]")
                self._show_available_dates()
                return
            
            console.print()
            
            # Show summary
            panel = create_summary_panel(data)
            console.print(panel)
            
            # Show apps
            apps = [
                {
                    "name": app,
                    "time": info["time"],
                    "percentage": info["percentage"]
                }
                for app, info in data.get("apps", {}).items()
            ]
            
            # Sort by time
            apps.sort(key=lambda x: x["time"], reverse=True)
            
            table = create_app_table(apps, title=f"Activity for {date}")
            console.print()
            console.print(table)
            console.print()
        
        else:
            # Show list of available dates
            self._show_available_dates()
    
    def _show_available_dates(self):
        """Show list of available dates"""
        dates = self.storage.get_all_dates()
        
        if not dates:
            print_info("No tracking history yet")
            console.print("[dim]Run 'trackly start' to begin tracking[/dim]\n")
            return
        
        console.print("\n[cyan bold]Available Dates:[/cyan bold]\n")
        
        for date in dates[:10]:  # Show last 10 dates
            data = self.storage.load_date(date)
            if data:
                total_time = data.get("total_time", 0)
                app_count = data.get("app_count", 0)
                
                console.print(f"  [green]{date}[/green] - {format_duration(total_time)} across {app_count} apps")
        
        if len(dates) > 10:
            console.print(f"\n[dim]... and {len(dates) - 10} more dates[/dim]")
        
        console.print("\n[cyan]View specific date:[/cyan]")
        console.print("  [green]trackly history YYYY-MM-DD[/green]\n")
    
    def summary(self):
        """Show summary by application"""
        # Get all-time app summary
        app_totals = self.storage.get_app_summary()
        
        if not app_totals:
            print_info("No tracking data available")
            console.print("[dim]Run 'trackly start' to begin tracking[/dim]\n")
            return
        
        # Calculate total
        total_time = sum(app_totals.values())
        
        # Create app list with percentages
        apps = [
            {
                "name": app,
                "time": time_spent,
                "percentage": (time_spent / total_time * 100) if total_time > 0 else 0
            }
            for app, time_spent in app_totals.items()
        ]
        
        # Sort by time
        apps.sort(key=lambda x: x["time"], reverse=True)
        
        console.print()
        console.print(f"[cyan bold]All-Time Summary[/cyan bold]")
        console.print(f"[dim]Total tracked: {format_duration(total_time)}[/dim]\n")
        
        # Show top 20 apps
        table = create_app_table(apps[:20], title="Application Summary (All Time)")
        console.print(table)
        
        if len(apps) > 20:
            console.print(f"\n[dim]... and {len(apps) - 20} more applications[/dim]\n")
        else:
            console.print()
    
    def export(self, output_file: Optional[str] = None):
        """Export all data to JSON"""
        try:
            output_file = self._validate_local_filename(output_file, ".json")
            
            file_path = self.storage.export_all(output_file)
            
            print_success("Data exported successfully")
            console.print(f"[cyan]File:[/cyan] {file_path}\n")
            
            # Show file info
            import os
            file_size = os.path.getsize(file_path)
            console.print(f"[dim]Size: {file_size / 1024:.1f} KB[/dim]\n")
        
        except Exception as e:
            print_error(f"Export failed: {str(e)}")

    def export_csv(self, output_file: Optional[str] = None):
        """Export all data to CSV"""
        try:
            output_file = self._validate_local_filename(
                output_file,
                ".csv",
                default_prefix="trackly_export",
            )
            file_path = self.storage.export_csv(output_file)
            print_success("CSV exported successfully")
            console.print(f"[cyan]File:[/cyan] {file_path}\n")
        except Exception as e:
            print_error(f"CSV export failed: {str(e)}")

    def import_csv(self, input_file: Optional[str] = None):
        """Import data from CSV"""
        if not input_file:
            print_error("CSV filename is required")
            console.print("[dim]Example: trackly import-csv trackly_export.csv[/dim]\n")
            return

        try:
            input_file = self._validate_local_filename(input_file, ".csv")
            result = self.storage.import_csv(input_file, merge=True)
            print_success("CSV imported successfully")
            console.print(
                f"[cyan]Rows:[/cyan] {result['rows']}  "
                f"[cyan]Dates updated:[/cyan] {result['dates']}\n"
            )
        except Exception as e:
            print_error(f"CSV import failed: {str(e)}")

    def privacy(self, mode: Optional[str] = None):
        """Show or update privacy mode"""
        if not mode:
            config = self.config_store.load()
            console.print()
            console.print("[cyan bold]Privacy Mode:[/cyan bold]")
            console.print(f"  Current: [green]{config.privacy_mode}[/green]")
            console.print("\n[cyan]Available modes:[/cyan]")
            console.print("  [green]app-only[/green]      Store only application names")
            console.print("  [green]browser-tabs[/green]  Store titles only for browser windows")
            console.print("  [green]titles[/green]        Store all active window titles\n")
            return

        normalized = mode.strip().lower().replace("-", "_")
        if normalized not in {"app_only", "browser_tabs", "titles"}:
            print_error("Invalid privacy mode")
            console.print("[dim]Use: app-only, browser-tabs, or titles[/dim]\n")
            return

        config = self.config_store.update(
            privacy_mode=normalized,
            browser_tab_tracking_enabled=(normalized == "browser_tabs"),
        )
        print_success(f"Privacy mode set to {config.privacy_mode}")
        if self.process_mgr.is_running():
            console.print("[yellow]Restart tracking for this change to take effect.[/yellow]\n")

    def idle(self, args: list[str]):
        """Show or update idle detection settings"""
        if not args:
            config = self.config_store.load()
            console.print()
            console.print("[cyan bold]Idle Detection:[/cyan bold]")
            console.print(f"  Enabled: [green]{config.idle_detection_enabled}[/green]")
            console.print(
                f"  Threshold: [green]{format_duration(config.idle_threshold_seconds)}[/green]"
            )
            console.print(f"  Count grace period: [green]{config.count_idle_grace}[/green]\n")
            console.print("[cyan]Examples:[/cyan]")
            console.print("  [green]trackly idle on[/green]")
            console.print("  [green]trackly idle off[/green]")
            console.print("  [green]trackly idle threshold 10m[/green]\n")
            return

        action = args[0].lower()
        if action in {"on", "enable", "enabled"}:
            self.config_store.update(idle_detection_enabled=True)
            print_success("Idle detection enabled")
        elif action in {"off", "disable", "disabled"}:
            self.config_store.update(idle_detection_enabled=False)
            print_success("Idle detection disabled")
        elif action == "threshold" and len(args) >= 2:
            seconds = self._parse_duration(args[1])
            if seconds < 30:
                print_error("Idle threshold must be at least 30 seconds")
                return
            self.config_store.update(idle_threshold_seconds=int(seconds))
            print_success(f"Idle threshold set to {format_duration(seconds)}")
        else:
            print_error("Invalid idle command")
            console.print("[dim]Use: trackly idle, idle on, idle off, or idle threshold 10m[/dim]\n")
            return

        if self.process_mgr.is_running():
            console.print("[yellow]Restart tracking for this change to take effect.[/yellow]\n")

    def adjust(self, args: list[str]):
        """Manually correct tracked time"""
        if len(args) < 2:
            print_error("Application name and duration are required")
            console.print("[dim]Example: trackly adjust \"Visual Studio Code\" 30m[/dim]")
            console.print("[dim]Example: trackly adjust \"Google Chrome\" -15m 2026-05-28[/dim]\n")
            return

        app_name = args[0]
        try:
            seconds = self._parse_duration(args[1], allow_negative=True)
        except ValueError as e:
            print_error(str(e))
            return

        date = args[2] if len(args) >= 3 else datetime.now().strftime("%Y-%m-%d")
        try:
            updated = self.storage.apply_correction(date, app_name, seconds)
            print_success("Manual correction applied")
            total = updated.get("total_time", 0)
            console.print(f"[cyan]Date:[/cyan] {date}")
            console.print(f"[cyan]Total now:[/cyan] {format_duration(total)}\n")
        except Exception as e:
            print_error(f"Correction failed: {str(e)}")
    
    def clear(self):
        """Clear all tracking data"""
        console.print()
        console.print("[yellow bold]Warning[/yellow bold]")
        console.print("This will permanently delete ALL tracking data.\n")
        
        # Show what will be deleted
        storage_info = self.storage.get_storage_info()
        console.print(f"[dim]Location: {storage_info.get('location')}[/dim]")
        console.print(f"[dim]Files: {storage_info.get('file_count', 0)}[/dim]")
        console.print(f"[dim]Size: {storage_info.get('total_size_mb', 0)} MB[/dim]\n")
        
        # Confirm
        if not Confirm.ask("[red]Are you sure you want to delete all data?[/red]", default=False):
            print_info("Clear cancelled")
            return
        
        # Double confirm
        if not Confirm.ask("[red bold]Really delete everything? This cannot be undone![/red bold]", default=False):
            print_info("Clear cancelled")
            return
        
        # Clear data
        success = self.storage.clear_all_data()
        
        if success:
            print_success("All tracking data has been deleted")
        else:
            print_error("Failed to clear data")
    
    def help(self, command: Optional[str] = None):
        """Show help information"""
        show_banner()

        if command:
            topic = HELP_TOPICS.get(command.lower())
            if not topic:
                print_error(f"No help topic for '{command}'")
                console.print("[dim]Run 'trackly help' to see available commands.[/dim]\n")
                return

            console.print(f"[cyan bold]{escape(topic['usage'])}[/cyan bold]")
            console.print(f"{topic['summary']}\n")
            for detail in topic["details"]:
                console.print(f"  - {detail}")
            console.print()
            console.print("[cyan]Examples[/cyan]")
            for example in topic["examples"]:
                console.print(f"  {example}")
            console.print()
            return

        console.print("[cyan bold]Commands[/cyan bold]\n")

        for group_name, command_names in HELP_GROUPS:
            console.print(f"[cyan]{group_name}[/cyan]")
            for name in command_names:
                topic = HELP_TOPICS[name]
                console.print(f"  [green]{name:<10}[/green] {topic['summary']}")
            console.print()

        console.print("[cyan]Useful first run[/cyan]")
        console.print("  trackly privacy app-only")
        console.print("  trackly idle threshold 10m")
        console.print("  trackly start")
        console.print()
        console.print("[dim]Use 'trackly help COMMAND' for details, for example 'trackly help export'.[/dim]\n")

        console.print("[cyan]Data location[/cyan]")
        storage_info = self.storage.get_storage_info()
        console.print(f"  {storage_info.get('location', 'Unknown')}\n")
    
    def sysinfo(self):
        """Show system information and platform details"""
        from backend.platform_utils import get_platform, check_platform_dependencies, get_data_directory
        import platform as plat
        
        console.print()
        console.print("[cyan bold]System Information:[/cyan bold]\n")
        
        # Platform info
        system = get_platform()
        console.print(f"  [green]Platform:[/green] {system.capitalize()}")
        console.print(f"  [green]OS:[/green] {plat.system()} {plat.release()}")
        console.print(f"  [green]Python:[/green] {plat.python_version()}")
        
        # Display server (Linux only)
        if system == 'linux':
            import os
            session_type = os.getenv('XDG_SESSION_TYPE', 'unknown')
            console.print(f"  [green]Display Server:[/green] {session_type}")
        
        console.print()

        # Check dependencies
        deps_ok, deps_msg = check_platform_dependencies()

        if deps_ok:
            console.print("[green]OK All platform dependencies available[/green]")
        else:
            console.print("[yellow]Missing dependencies:[/yellow]")
            console.print(f"[dim]{deps_msg}[/dim]")

        console.print()

        # Data directory
        data_dir = get_data_directory()
        console.print(f"[cyan]Data Directory:[/cyan]")
        console.print(f"  {data_dir}")

        # Storage info
        storage_info = self.storage.get_storage_info()
        if storage_info.get('exists'):
            console.print(f"\n[cyan]Storage Stats:[/cyan]")
            console.print(f"  Files: {storage_info.get('file_count', 0)}")
            console.print(f"  Size: {storage_info.get('total_size_mb', 0):.2f} MB")

        console.print()

    @staticmethod
    def _parse_duration(value: str, allow_negative: bool = False) -> float:
        """Parse durations like 30m, 1h, 1h30m, 45s."""
        raw = value.strip().lower().replace(" ", "")
        sign = 1
        if raw.startswith("-"):
            if not allow_negative:
                raise ValueError("Negative durations are not allowed here")
            sign = -1
            raw = raw[1:]
        elif raw.startswith("+"):
            raw = raw[1:]

        if not raw:
            raise ValueError("Duration is required")

        matches = re.findall(r"(\d+(?:\.\d+)?)(h|m|s)", raw)
        if not matches:
            raise ValueError("Use a duration like 30m, 1h, 1h30m, or -15m")

        consumed = "".join(f"{num}{unit}" for num, unit in matches)
        if consumed != raw:
            raise ValueError("Use a duration like 30m, 1h, 1h30m, or -15m")

        total = 0.0
        for number, unit in matches:
            amount = float(number)
            if unit == "h":
                total += amount * 3600
            elif unit == "m":
                total += amount * 60
            else:
                total += amount

        return sign * total

    @staticmethod
    def _validate_local_filename(
        filename: Optional[str],
        suffix: str,
        default_prefix: Optional[str] = None,
    ) -> Optional[str]:
        if not filename:
            return None

        import os

        basename = os.path.basename(filename)
        if basename != filename:
            raise ValueError("Use a filename in the current directory, not a path")
        if not basename.lower().endswith(suffix):
            raise ValueError(f"Filename must end with {suffix}")
        if not re.match(r'^[\w\-. ]+$', basename, re.IGNORECASE):
            raise ValueError("Filename contains unsupported characters")
        if default_prefix and not basename:
            return f"{default_prefix}{suffix}"
        return basename

