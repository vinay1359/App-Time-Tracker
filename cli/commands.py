"""
Command Handlers for Trackly
Implements all CLI commands with clean, professional output
"""

import sys
import platform
import subprocess
from datetime import datetime
from typing import Optional
from rich.console import Console
from rich.table import Table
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
    create_status_panel, print_success, print_error,
    print_warning, print_info
)
from .banner import show_banner, VERSION

console = Console(force_terminal=True, legacy_windows=False)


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
            
            # Show important information
            console.print("[yellow bold]⚠️  IMPORTANT:[/yellow bold]")
            console.print("  • Tracker is now running in the background")
            console.print("  • It will continue even if you close this window")
            console.print("  • Your activity is being monitored and saved locally\n")
            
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
            status_text.append("✅ TRACKING ACTIVE\n\n", style="green bold")
            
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
            text = Text("⭕ Tracking is not active", style="yellow")
            panel = Panel(text, title="Status", border_style="yellow")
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
            # Validate output filename if provided
            if output_file:
                import os
                import re
                # Get just the filename, not the path
                filename = os.path.basename(output_file)
                # Validate filename (alphanumeric, underscore, hyphen, dot only)
                if not re.match(r'^[\w\-. ]+\.json$', filename, re.IGNORECASE):
                    print_error("Invalid filename. Use only letters, numbers, underscore, hyphen, and spaces.")
                    console.print("[dim]Example: my_export_2026.json[/dim]\n")
                    return
                # Use only the sanitized filename in current directory
                output_file = filename
            
            file_path = self.storage.export_all(output_file)
            
            print_success(f"Data exported successfully")
            console.print(f"[cyan]File:[/cyan] {file_path}\n")
            
            # Show file info
            import os
            file_size = os.path.getsize(file_path)
            console.print(f"[dim]Size: {file_size / 1024:.1f} KB[/dim]\n")
        
        except Exception as e:
            print_error(f"Export failed: {str(e)}")
    
    def clear(self):
        """Clear all tracking data"""
        console.print()
        console.print("[yellow bold]⚠️  WARNING:[/yellow bold]")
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
    
    def help(self):
        """Show help information"""
        show_banner()
        
        console.print("[cyan bold]Available Commands:[/cyan bold]\n")
        
        # Create commands table
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Command", style="green")
        table.add_column("Description", style="dim")
        
        commands = [
            ("trackly start", "Start tracking in background"),
            ("trackly stop", "Stop tracking and save data"),
            ("trackly status", "Check if tracking is active"),
            ("trackly today", "View today's summary"),
            ("trackly history", "List all tracked dates"),
            ("trackly history DATE", "View specific date (YYYY-MM-DD)"),
            ("trackly summary", "Summary by application (all time)"),
            ("trackly export", "Export all data to JSON"),
            ("trackly clear", "Delete all tracking data"),
            ("trackly sysinfo", "Show system and platform information"),
            ("trackly help", "Show this help message"),
            ("trackly version", "Show version information"),
        ]
        
        for cmd, desc in commands:
            table.add_row(cmd, desc)
        
        console.print(table)
        
        console.print("\n[cyan bold]Examples:[/cyan bold]\n")
        console.print("  [green]trackly start[/green]              # Start tracking")
        console.print("  [green]trackly status[/green]             # Check status")
        console.print("  [green]trackly today[/green]              # View today")
        console.print("  [green]trackly history 2026-01-15[/green] # View specific date")
        console.print("  [green]trackly export[/green]             # Export data\n")
        
        console.print("[yellow bold]⚠️  Background Tracking:[/yellow bold]")
        console.print("  Once started, tracking runs as a background process.")
        console.print("  It continues even if you close the terminal.")
        console.print("  A system tray icon shows session time (hover); use the menu to open today's summary in CMD/terminal.")
        console.print("  Use 'trackly stop' to stop tracking.\n")
        
        console.print("[cyan]Data Location:[/cyan]")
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
            console.print("[green]✓ All platform dependencies available[/green]")
        else:
            console.print("[yellow]⚠ Missing dependencies:[/yellow]")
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

