"""
Data formatting utilities for CLI output
Handles time formatting, percentages, progress bars, and colors
"""

from rich.console import Console
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn
from rich.text import Text
from rich.panel import Panel
from typing import Dict, List, Tuple
import math

console = Console()


def format_time(seconds: float) -> str:
    """
    Convert seconds to human-readable format
    Examples: 3h 45m, 2m 30s, 45s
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
    """Format percentage with 1 decimal place"""
    return f"{value:.1f}%"


def create_progress_bar(percentage: float, width: int = 30) -> str:
    """
    Create a Unicode progress bar
    
    Args:
        percentage: Value from 0-100
        width: Character width of the bar
    
    Returns:
        Unicode progress bar string
    """
    filled = int((percentage / 100) * width)
    bar = "█" * filled + "░" * (width - filled)
    return bar


def get_category_color(app_name: str) -> str:
    """
    Get color code for app based on category
    
    Returns:
        Rich color name
    """
    app_lower = app_name.lower()
    
    # Development tools - blue
    dev_apps = ["code", "visual studio", "rider", "pycharm", "webstorm", "android studio", 
                "intellij", "eclipse", "sublime", "atom", "notepad++", "vim", "emacs"]
    
    # Browsers - cyan
    browsers = ["chrome", "firefox", "edge", "safari", "opera", "brave"]
    
    # Communication - green
    communication = ["slack", "teams", "discord", "zoom", "skype", "telegram", "whatsapp"]
    
    # Entertainment - magenta
    entertainment = ["spotify", "youtube", "netflix", "vlc", "media player", "steam", "game"]
    
    # Productivity - yellow
    productivity = ["excel", "word", "powerpoint", "notion", "obsidian", "evernote", "onenote"]
    
    for app in dev_apps:
        if app in app_lower:
            return "bright_blue"
    
    for app in browsers:
        if app in app_lower:
            return "cyan"
    
    for app in communication:
        if app in app_lower:
            return "green"
    
    for app in entertainment:
        if app in app_lower:
            return "magenta"
    
    for app in productivity:
        if app in app_lower:
            return "yellow"
    
    return "white"


def create_app_table(app_data: List[Dict], show_bars: bool = True, max_rows: int = None) -> Table:
    """
    Create a rich table for application time data
    
    Args:
        app_data: List of dicts with keys: app_name, time_seconds, percentage
        show_bars: Whether to show progress bars
        max_rows: Maximum number of rows to display
    
    Returns:
        Rich Table object
    """
    table = Table(show_header=True, header_style="bold cyan", border_style="dim")
    
    table.add_column("Application", style="bold", width=25)
    if show_bars:
        table.add_column("Usage", width=35)
    table.add_column("Time", justify="right", width=12)
    table.add_column("%", justify="right", width=8)
    
    # Sort by time (descending)
    sorted_data = sorted(app_data, key=lambda x: x.get('time_seconds', 0), reverse=True)
    
    # Limit rows if specified
    if max_rows:
        sorted_data = sorted_data[:max_rows]
    
    for app in sorted_data:
        app_name = app.get('app_name', 'Unknown')
        time_seconds = app.get('time_seconds', 0)
        percentage = app.get('percentage', 0)
        
        color = get_category_color(app_name)
        
        # Format cells
        name_text = Text(app_name, style=color)
        time_text = format_time(time_seconds)
        pct_text = format_percentage(percentage)
        
        if show_bars:
            bar = create_progress_bar(percentage, width=25)
            bar_text = Text(bar, style=color) + Text(f" {pct_text}", style="dim")
            table.add_row(name_text, bar_text, time_text, "")
        else:
            table.add_row(name_text, time_text, pct_text)
    
    return table


def create_status_panel(
    status: str,
    total_time: float,
    app_count: int,
    current_app: str = None,
    current_window: str = None,
    is_paused: bool = False
) -> Panel:
    """
    Create a status panel for the header
    
    Returns:
        Rich Panel object
    """
    # Status indicator
    if is_paused:
        status_icon = "⏸️"
        status_color = "yellow"
        status_text = "Paused"
    elif status == "tracking":
        status_icon = "●"
        status_color = "green"
        status_text = "Tracking"
    else:
        status_icon = "○"
        status_color = "red"
        status_text = "Stopped"
    
    # Build status line
    lines = []
    
    status_line = Text()
    status_line.append("Status: ", style="dim")
    status_line.append(f"{status_icon} {status_text}", style=f"bold {status_color}")
    status_line.append("  |  ", style="dim")
    status_line.append("Total Today: ", style="dim")
    status_line.append(format_time(total_time), style="bold cyan")
    status_line.append("  |  ", style="dim")
    status_line.append("Apps: ", style="dim")
    status_line.append(str(app_count), style="bold")
    
    lines.append(status_line)
    
    # Current activity
    if current_app and not is_paused:
        activity_line = Text()
        activity_line.append("Current: ", style="dim")
        activity_line.append(current_app, style=f"bold {get_category_color(current_app)}")
        if current_window:
            # Truncate long window titles
            window_display = current_window[:60] + "..." if len(current_window) > 60 else current_window
            activity_line.append(f" - {window_display}", style="dim italic")
        lines.append(activity_line)
    
    # Combine lines
    content = Text("\n").join(lines)
    
    return Panel(
        content,
        border_style="bright_blue",
        padding=(0, 1)
    )


def create_help_text() -> Text:
    """Create help text for keyboard shortcuts"""
    help_text = Text()
    help_text.append("\n[Commands] ", style="bold cyan")
    help_text.append("[p]", style="yellow")
    help_text.append("ause  ", style="dim")
    help_text.append("[r]", style="yellow")
    help_text.append("esume  ", style="dim")
    help_text.append("[h]", style="yellow")
    help_text.append("istory  ", style="dim")
    help_text.append("[g]", style="yellow")
    help_text.append("oals  ", style="dim")
    help_text.append("[e]", style="yellow")
    help_text.append("xport  ", style="dim")
    help_text.append("[q]", style="yellow")
    help_text.append("uit", style="dim")
    
    return help_text


def create_summary_cards(total_time: float, app_count: int, top_app: str = None, top_time: float = 0) -> Table:
    """
    Create summary statistics cards
    
    Returns:
        Rich Table with summary stats
    """
    table = Table.grid(padding=1)
    table.add_column(justify="center")
    table.add_column(justify="center")
    table.add_column(justify="center")
    
    # Total Time Card
    time_panel = Panel(
        Text(format_time(total_time), style="bold bright_cyan", justify="center") + 
        Text("\nTotal Time", style="dim", justify="center"),
        border_style="cyan",
        width=20
    )
    
    # App Count Card
    count_panel = Panel(
        Text(str(app_count), style="bold bright_green", justify="center") + 
        Text("\nApplications", style="dim", justify="center"),
        border_style="green",
        width=20
    )
    
    # Top App Card
    if top_app:
        top_text = Text(top_app[:15], style=f"bold {get_category_color(top_app)}", justify="center")
        top_text.append(f"\n{format_time(top_time)}", style="dim")
        top_panel = Panel(
            top_text,
            title="Most Used",
            border_style="magenta",
            width=20
        )
    else:
        top_panel = Panel(
            Text("N/A", style="dim", justify="center"),
            title="Most Used",
            border_style="dim",
            width=20
        )
    
    table.add_row(time_panel, count_panel, top_panel)
    
    return table
