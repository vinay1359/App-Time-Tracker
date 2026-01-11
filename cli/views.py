"""
View components for different CLI screens
Provides formatted output for various commands
"""

from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich.tree import Tree
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import calendar

from .formatters import (
    format_time, 
    format_percentage, 
    create_app_table, 
    create_summary_cards,
    get_category_color
)

console = Console()


class TodayView:
    """Render today's tracking summary"""
    
    @staticmethod
    def render(data: Dict, detailed: bool = True):
        """
        Render today's data
        
        Args:
            data: Dict with keys: date, apps, total_time, is_paused, current_app, current_window
            detailed: Show detailed view with charts
        """
        console.print("\n")
        
        # Header
        title = Text("📊 Today's Time Tracking", style="bold bright_cyan")
        date_text = Text(f"Date: {data.get('date', 'N/A')}", style="dim")
        
        console.print(Panel(
            Group(title, date_text),
            border_style="cyan",
            padding=(0, 1)
        ))
        
        apps = data.get('apps', [])
        total_time = data.get('total_time', 0)
        
        if not apps:
            console.print("\n[yellow]No tracking data yet. Start tracking to see your activity![/yellow]\n")
            return
        
        # Summary cards
        if detailed:
            console.print("\n")
            top_app = apps[0] if apps else None
            summary = create_summary_cards(
                total_time=total_time,
                app_count=len(apps),
                top_app=top_app.get('app_name') if top_app else None,
                top_time=top_app.get('time_seconds', 0) if top_app else 0
            )
            console.print(summary)
        
        # Application table
        console.print("\n")
        table = create_app_table(apps, show_bars=detailed)
        console.print(table)
        
        # Current activity
        if not data.get('is_paused', False):
            current_app = data.get('current_app')
            current_window = data.get('current_window')
            
            if current_app:
                console.print("\n")
                current_text = Text("Currently tracking: ", style="dim")
                current_text.append(current_app, style=f"bold {get_category_color(current_app)}")
                if current_window:
                    current_text.append(f"\n{current_window}", style="dim italic")
                console.print(Panel(current_text, border_style="green", padding=(0, 1)))
        else:
            console.print("\n[yellow]⏸️  Tracking is paused[/yellow]")
        
        console.print("\n")


class HistoryView:
    """Render historical tracking data"""
    
    @staticmethod
    def render(data: Dict, date: str):
        """
        Render historical data for a specific date
        
        Args:
            data: Dict with keys: date, apps, total_time
            date: Date string being displayed
        """
        console.print("\n")
        
        # Header
        title = Text(f"📅 History - {date}", style="bold bright_magenta")
        console.print(Panel(title, border_style="magenta", padding=(0, 1)))
        
        apps = data.get('apps', [])
        total_time = data.get('total_time', 0)
        
        if not apps:
            console.print(f"\n[yellow]No tracking data found for {date}[/yellow]\n")
            return
        
        # Summary
        console.print("\n")
        summary = create_summary_cards(
            total_time=total_time,
            app_count=len(apps),
            top_app=apps[0].get('app_name') if apps else None,
            top_time=apps[0].get('time_seconds', 0) if apps else 0
        )
        console.print(summary)
        
        # Application table
        console.print("\n")
        table = create_app_table(apps, show_bars=True)
        console.print(table)
        console.print("\n")
    
    @staticmethod
    def render_calendar(available_dates: List[str], year: int, month: int):
        """
        Render a calendar showing available tracking dates
        
        Args:
            available_dates: List of date strings (YYYY-MM-DD)
            year: Year to display
            month: Month to display
        """
        console.print("\n")
        
        # Header
        month_name = calendar.month_name[month]
        title = Text(f"📅 {month_name} {year}", style="bold bright_cyan")
        console.print(Panel(title, border_style="cyan", padding=(0, 1)))
        
        # Create calendar
        cal = calendar.monthcalendar(year, month)
        
        # Table for calendar
        table = Table.grid(padding=1)
        for _ in range(7):
            table.add_column(justify="center", width=4)
        
        # Header row
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        table.add_row(*[Text(d, style="bold cyan") for d in days])
        
        # Calendar rows
        for week in cal:
            row = []
            for day in week:
                if day == 0:
                    row.append(Text(""))
                else:
                    date_str = f"{year}-{month:02d}-{day:02d}"
                    if date_str in available_dates:
                        row.append(Text(str(day), style="bold green"))
                    else:
                        row.append(Text(str(day), style="dim"))
            table.add_row(*row)
        
        console.print("\n", table, "\n")
        console.print("[dim]Green dates have tracking data available[/dim]\n")


class GoalsView:
    """Render goals and limits"""
    
    @staticmethod
    def render(goals_data: Dict):
        """
        Render goals and limits
        
        Args:
            goals_data: Dict with keys: daily_goals, app_limits
        """
        console.print("\n")
        
        # Header
        title = Text("🎯 Goals & Limits", style="bold bright_yellow")
        console.print(Panel(title, border_style="yellow", padding=(0, 1)))
        
        daily_goals = goals_data.get('daily_goals', [])
        app_limits = goals_data.get('app_limits', [])
        
        # Daily Goals
        console.print("\n[bold cyan]Daily Goals[/bold cyan]")
        if daily_goals:
            table = Table(show_header=True, header_style="bold cyan")
            table.add_column("Target", width=30)
            table.add_column("Type", width=15)
            table.add_column("Goal Time", justify="right", width=15)
            table.add_column("Status", width=10)
            
            for goal in daily_goals:
                target = goal.get('target_name', 'Unknown')
                target_type = goal.get('target_type', 'app')
                limit_seconds = goal.get('limit_seconds', 0)
                enabled = goal.get('enabled', True)
                
                status = "✓ Active" if enabled else "○ Inactive"
                status_style = "green" if enabled else "dim"
                
                table.add_row(
                    target,
                    target_type.capitalize(),
                    format_time(limit_seconds),
                    Text(status, style=status_style)
                )
            
            console.print(table)
        else:
            console.print("[dim]  No daily goals set[/dim]")
        
        # App Limits
        console.print("\n[bold red]Application Limits[/bold red]")
        if app_limits:
            table = Table(show_header=True, header_style="bold red")
            table.add_column("Application", width=30)
            table.add_column("Time Limit", justify="right", width=15)
            table.add_column("Status", width=10)
            
            for limit in app_limits:
                app_name = limit.get('target_name', 'Unknown')
                limit_seconds = limit.get('limit_seconds', 0)
                enabled = limit.get('enabled', True)
                
                status = "✓ Active" if enabled else "○ Inactive"
                status_style = "green" if enabled else "dim"
                
                table.add_row(
                    app_name,
                    format_time(limit_seconds),
                    Text(status, style=status_style)
                )
            
            console.print(table)
        else:
            console.print("[dim]  No app limits set[/dim]")
        
        console.print("\n")


class ReportsView:
    """Render reports and analytics"""
    
    @staticmethod
    def render_summary(data: Dict, days: int = 7):
        """
        Render a summary report for the last N days
        
        Args:
            data: Dict with aggregated data
            days: Number of days in the report
        """
        console.print("\n")
        
        # Header
        title = Text(f"📈 {days}-Day Summary Report", style="bold bright_green")
        console.print(Panel(title, border_style="green", padding=(0, 1)))
        
        total_time = data.get('total_time', 0)
        total_days = data.get('days_tracked', 0)
        apps = data.get('apps', [])
        
        # Overall stats
        console.print("\n[bold cyan]Overall Statistics[/bold cyan]\n")
        
        stats_table = Table.grid(padding=1)
        stats_table.add_column(width=25)
        stats_table.add_column(width=20)
        
        stats_table.add_row(
            Text("Total Tracking Time:", style="dim"),
            Text(format_time(total_time), style="bold cyan")
        )
        stats_table.add_row(
            Text("Days Tracked:", style="dim"),
            Text(str(total_days), style="bold cyan")
        )
        if total_days > 0:
            avg_per_day = total_time / total_days
            stats_table.add_row(
                Text("Average per Day:", style="dim"),
                Text(format_time(avg_per_day), style="bold cyan")
            )
        stats_table.add_row(
            Text("Total Applications:", style="dim"),
            Text(str(len(apps)), style="bold cyan")
        )
        
        console.print(stats_table)
        
        # Top applications
        console.print("\n[bold cyan]Top Applications[/bold cyan]\n")
        if apps:
            table = create_app_table(apps[:10], show_bars=True, max_rows=10)
            console.print(table)
        else:
            console.print("[dim]No application data available[/dim]")
        
        console.print("\n")
    
    @staticmethod
    def render_category_breakdown(categories: Dict[str, float]):
        """
        Render breakdown by category
        
        Args:
            categories: Dict mapping category name to total seconds
        """
        console.print("\n[bold cyan]Category Breakdown[/bold cyan]\n")
        
        if not categories:
            console.print("[dim]No category data available[/dim]\n")
            return
        
        total = sum(categories.values())
        
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Category", width=20)
        table.add_column("Usage", width=35)
        table.add_column("Time", justify="right", width=12)
        table.add_column("%", justify="right", width=8)
        
        # Sort by time
        sorted_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)
        
        for category, seconds in sorted_categories:
            percentage = (seconds / total * 100) if total > 0 else 0
            
            # Create progress bar
            bar_width = 25
            filled = int((percentage / 100) * bar_width)
            bar = "█" * filled + "░" * (bar_width - filled)
            
            table.add_row(
                category.capitalize(),
                bar + f" {format_percentage(percentage)}",
                format_time(seconds),
                ""
            )
        
        console.print(table)
        console.print("\n")


class HelpView:
    """Render help and usage information"""
    
    @staticmethod
    def render():
        """Display comprehensive help information with Time branding"""
        from .banner import show_banner
        from .command_suggestions import show_command_categories
        
        # Show banner
        show_banner(mini=False)
        
        console.print("\n")
        
        # Quick Start Section
        console.print("[bold cyan]Quick Start[/bold cyan]\n")
        
        quick_start = Table.grid(padding=(0, 2))
        quick_start.add_column(width=25, style="cyan")
        quick_start.add_column()
        
        quick_start.add_row(
            "time",
            "Launch live dashboard"
        )
        quick_start.add_row(
            "time start",
            "Start tracking"
        )
        quick_start.add_row(
            "time today",
            "View today's summary"
        )
        quick_start.add_row(
            "time help",
            "Show this help"
        )
        
        console.print(quick_start)
        console.print()
        
        # Show categorized commands
        show_command_categories()
        
        # Keyboard Shortcuts
        console.print("[bold cyan]Keyboard Shortcuts[/bold cyan]\n")
        
        shortcuts = Table.grid(padding=(0, 2))
        shortcuts.add_column(width=20, style="cyan")
        shortcuts.add_column()
        
        shortcuts.add_row("Ctrl + P", "Pause/Resume")
        shortcuts.add_row("Ctrl + Shift + Q", "Stop tracking")
        
        console.print(shortcuts)
        console.print()
        
        # Usage Examples
        console.print("[bold cyan]Examples[/bold cyan]\n")
        
        examples_table = Table(show_header=False, show_edge=False, padding=(0, 2), box=None)
        examples_table.add_column(style="cyan", width=35)
        examples_table.add_column(style="dim", width=50)
        
        examples = [
            ("time", "Open live dashboard"),
            ("time start", "Begin tracking"),
            ("time status", "Check tracking status"),
            ("time today", "Today's summary"),
            ("time history", "List available dates"),
            ("time history 2026-01-10", "View specific date"),
            ("time report --days 7", "7-day report"),
            ("time export --format json", "Export as JSON"),
            ("time export --format csv", "Export as CSV"),
        ]
        
        for cmd, desc in examples:
            examples_table.add_row(cmd, desc)
        
        console.print(examples_table)
        console.print()
        
        # Privacy & Data
        console.print("[bold cyan]Privacy & Storage[/bold cyan]\n")
        
        privacy_info = Text.assemble(
            ("Local Storage", "bold white"), (" - All data stays on your machine\n", "dim"),
            ("No Telemetry", "bold white"), (" - Zero tracking or analytics\n", "dim"),
            ("Private Browsing", "bold white"), (" - Auto-pause on incognito mode\n", "dim"),
            ("Open Source", "bold white"), (" - Fully transparent code\n", "dim"),
            ("\nData Location: ", "dim"),
            ("%LOCALAPPDATA%\\Time\\daily\\", "cyan"),
        )
        
        console.print(Panel(privacy_info, border_style="dim", padding=(1, 2)))
        console.print()
