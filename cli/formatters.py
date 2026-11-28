"""
Output Formatters for Trackly
Clean, professional formatting utilities
"""

import sys
import platform
import re
from datetime import timedelta
from typing import Dict, List, NoReturn
from rich import box
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.markup import escape

# Configure console with UTF-8 encoding for Windows
if platform.system() == 'Windows':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

console = Console(legacy_windows=False, highlight=False)
_CONTROL_CODES = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def escape_text(value: str) -> str:
    return escape(_CONTROL_CODES.sub("", value))


def format_duration(seconds: float) -> str:
    """
    Format seconds into human-readable duration
    
    Args:
        seconds: Duration in seconds
    
    Returns:
        Formatted string (e.g., "2h 34m", "45m 12s", "23s")
    """
    if seconds < 60:
        return f"{int(seconds)}s"
    
    minutes = int(seconds // 60)
    remaining_seconds = int(seconds % 60)
    
    if minutes < 60:
        if remaining_seconds > 0:
            return f"{minutes}m {remaining_seconds}s"
        return f"{minutes}m"
    
    hours = minutes // 60
    remaining_minutes = minutes % 60
    
    if remaining_minutes > 0:
        return f"{hours}h {remaining_minutes}m"
    return f"{hours}h"


def format_percentage(value: float) -> str:
    """Format percentage with color coding"""
    if value >= 50:
        return f"[red bold]{value:.1f}%[/red bold]"
    elif value >= 25:
        return f"[yellow]{value:.1f}%[/yellow]"
    else:
        return f"[green]{value:.1f}%[/green]"


def create_app_table(apps: List[Dict], title: str = "Application Usage") -> Table:
    """
    Create a formatted table of application usage
    
    Args:
        apps: List of app dictionaries with 'name', 'time', 'percentage'
        title: Table title
    
    Returns:
        Rich Table object
    """
    table = Table(title=title, show_header=True, header_style="bold cyan", box=box.ASCII)
    
    table.add_column("Application", style="cyan", no_wrap=True)
    table.add_column("Time", justify="right", style="green")
    table.add_column("Percentage", justify="right")
    table.add_column("Bar", width=30)
    
    for app in apps:
        name = app.get("name", "Unknown")
        time_seconds = app.get("time", 0)
        percentage = app.get("percentage", 0)
        
        # Create an ASCII progress bar so output is readable on every terminal.
        bar_length = int(percentage / 100 * 30)
        bar = "#" * bar_length + "-" * (30 - bar_length)
        
        table.add_row(
            Text(_CONTROL_CODES.sub("", name)),
            format_duration(time_seconds),
            format_percentage(percentage),
            bar
        )
    
    return table


def create_summary_panel(data: Dict) -> Panel:
    """
    Create a summary panel with key statistics
    
    Args:
        data: Dictionary with summary data
    
    Returns:
        Rich Panel object
    """
    total_time = data.get("total_time", 0)
    app_count = data.get("app_count", 0)
    date = data.get("date", "Unknown")
    
    summary_text = Text()
    summary_text.append("Date: ", style="bold")
    summary_text.append(f"{date}\n", style="cyan")
    
    summary_text.append("Total Time: ", style="bold")
    summary_text.append(f"{format_duration(total_time)}\n", style="green bold")
    
    summary_text.append("Applications: ", style="bold")
    summary_text.append(f"{app_count}", style="yellow")
    
    return Panel(
        summary_text,
        title="Summary",
        border_style="cyan",
        box=box.ASCII,
        padding=(1, 2)
    )


def create_status_panel(status: Dict) -> Panel:
    """
    Create a status panel showing current tracking state
    
    Args:
        status: Status dictionary from tracker
    
    Returns:
        Rich Panel object
    """
    is_running = status.get("is_running", False)
    is_paused = status.get("is_paused", False)
    
    if not is_running:
        text = Text("Tracking is not active", style="yellow")
        return Panel(text, title="Status", border_style="yellow", box=box.ASCII)
    
    status_text = Text()
    
    # Status indicator
    if is_paused:
        status_text.append("PAUSED\n\n", style="yellow bold")
    else:
        status_text.append("TRACKING ACTIVE\n\n", style="green bold")
    
    # Session duration
    session_duration = status.get("session_duration", 0)
    status_text.append("Session: ", style="bold")
    status_text.append(f"{format_duration(session_duration)}\n", style="cyan")
    
    # Current app
    current_app = status.get("current_app", "None")
    current_app_duration = status.get("current_app_duration", 0)
    
    status_text.append("Current App: ", style="bold")
    status_text.append(f"{current_app} ", style="cyan")
    status_text.append(f"({format_duration(current_app_duration)})\n", style="dim")
    
    # Today's stats
    total_time = status.get("total_time_today", 0)
    apps_count = status.get("apps_tracked_today", 0)
    
    status_text.append("Today: ", style="bold")
    status_text.append(f"{format_duration(total_time)} ", style="green")
    status_text.append(f"across {apps_count} apps", style="dim")
    
    return Panel(
        status_text,
        title="Tracking Status",
        border_style="green" if not is_paused else "yellow",
        box=box.ASCII,
        padding=(1, 2)
    )


def print_success(message: str):
    """Print success message"""
    console.print(f"\n[green]OK[/green] {escape_text(message)}\n")


def print_error(message: str) -> NoReturn:
    """Report a failed CLI operation and exit with a nonzero status."""
    console.print(f"\n[red]ERROR[/red] {escape_text(message)}\n")
    raise SystemExit(1)


def print_warning(message: str):
    """Print warning message"""
    console.print(f"\n[yellow]WARN[/yellow] {escape_text(message)}\n")


def print_info(message: str):
    """Print info message"""
    console.print(f"\n[cyan]INFO[/cyan] {escape_text(message)}\n")
