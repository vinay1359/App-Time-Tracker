"""
Live dashboard with auto-refreshing display
Provides real-time tracking visualization in the terminal
"""

from rich.live import Live
from rich.console import Console, Group
from rich.layout import Layout
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
import time
import threading
import sys
from typing import Optional

from .formatters import (
    create_app_table,
    create_status_panel,
    create_help_text,
    format_time
)

console = Console()


class LiveDashboard:
    """Interactive live dashboard for time tracking"""
    
    def __init__(self, tracker, data_manager):
        """
        Initialize dashboard
        
        Args:
            tracker: BackendTracker instance
            data_manager: DataManager instance
        """
        self.tracker = tracker
        self.data_manager = data_manager
        self.running = False
        self.paused = False
        self.refresh_interval = 2  # seconds
        
    def generate_layout(self) -> Layout:
        """Generate the dashboard layout"""
        layout = Layout()
        
        # Split into header, body, footer
        layout.split(
            Layout(name="header", size=5),
            Layout(name="body"),
            Layout(name="footer", size=3)
        )
        
        return layout
    
    def update_layout(self, layout: Layout):
        """Update the layout with current data"""
        
        # Get current data
        try:
            data = self.data_manager.get_today_data()
            apps_data = data.get('apps', {})
            
            # Convert to list format for table
            app_list = []
            total_time = 0
            
            for app_name, time_seconds in apps_data.items():
                total_time += time_seconds
                
            for app_name, time_seconds in apps_data.items():
                percentage = (time_seconds / total_time * 100) if total_time > 0 else 0
                app_list.append({
                    'app_name': app_name,
                    'time_seconds': time_seconds,
                    'percentage': percentage
                })
            
            # Sort by time
            app_list.sort(key=lambda x: x['time_seconds'], reverse=True)
            
            # Get current activity
            current_app = self.tracker.current_app if hasattr(self.tracker, 'current_app') else None
            current_window = self.tracker.current_window if hasattr(self.tracker, 'current_window') else None
            
            # Status
            is_tracking = self.tracker.tracking if hasattr(self.tracker, 'tracking') else False
            is_paused = self.tracker.paused if hasattr(self.tracker, 'paused') else False
            
            # Header - Status panel
            status_panel = create_status_panel(
                status="tracking" if is_tracking else "stopped",
                total_time=total_time,
                app_count=len(app_list),
                current_app=current_app,
                current_window=current_window,
                is_paused=is_paused
            )
            layout["header"].update(status_panel)
            
            # Body - Applications table
            if app_list:
                # Show top 15 apps
                table = create_app_table(app_list[:15], show_bars=True)
                body_panel = Panel(
                    table,
                    title="[bold cyan]Top Applications[/bold cyan]",
                    border_style="cyan",
                    padding=(1, 1)
                )
            else:
                no_data_text = Text(
                    "\n  No tracking data yet.\n  Switch between applications to start tracking!\n",
                    style="yellow",
                    justify="center"
                )
                body_panel = Panel(
                    no_data_text,
                    title="[bold cyan]Applications[/bold cyan]",
                    border_style="dim",
                    padding=(2, 1)
                )
            
            layout["body"].update(body_panel)
            
            # Footer - Help text
            help_text = create_help_text()
            footer_text = Text("Press ", style="dim")
            footer_text.append("Ctrl+C", style="bold red")
            footer_text.append(" to exit", style="dim")
            footer_text.append("  |  ", style="dim")
            footer_text.append("Updates every ", style="dim")
            footer_text.append(f"{self.refresh_interval}s", style="cyan")
            
            layout["footer"].update(Panel(
                footer_text,
                border_style="dim",
                padding=(0, 1)
            ))
            
        except Exception as e:
            # Error display
            error_text = Text(f"Error loading data: {str(e)}", style="red")
            layout["body"].update(Panel(error_text, border_style="red"))
    
    def run(self):
        """Run the live dashboard"""
        self.running = True
        
        # Create layout
        layout = self.generate_layout()
        
        # Display header
        console.clear()
        console.print("\n[bold bright_cyan]🚀 App-Time-Tracker - Live Dashboard[/bold bright_cyan]\n")
        console.print("[dim]Starting dashboard...[/dim]\n")
        
        try:
            with Live(layout, refresh_per_second=0.5, screen=False) as live:
                while self.running:
                    try:
                        self.update_layout(layout)
                        live.update(layout)
                        time.sleep(self.refresh_interval)
                    except KeyboardInterrupt:
                        self.running = False
                        break
                    except Exception as e:
                        console.print(f"[red]Dashboard error: {str(e)}[/red]")
                        time.sleep(self.refresh_interval)
        
        except KeyboardInterrupt:
            pass
        finally:
            console.print("\n[yellow]Dashboard stopped.[/yellow]\n")
    
    def stop(self):
        """Stop the dashboard"""
        self.running = False


class MinimalDashboard:
    """Simpler dashboard without live updates - for compatibility"""
    
    def __init__(self, tracker, data_manager):
        self.tracker = tracker
        self.data_manager = data_manager
        self.running = True
    
    def run(self):
        """Run a simple refreshing dashboard"""
        console.clear()
        console.print("\n[bold bright_cyan]🚀 App-Time-Tracker - Dashboard[/bold bright_cyan]\n")
        console.print("[dim]Press Ctrl+C to exit[/dim]\n")
        
        try:
            while self.running:
                # Get data
                data = self.data_manager.get_today_data()
                apps_data = data.get('apps', {})
                
                # Calculate stats
                app_list = []
                total_time = 0
                
                for app_name, time_seconds in apps_data.items():
                    total_time += time_seconds
                
                for app_name, time_seconds in apps_data.items():
                    percentage = (time_seconds / total_time * 100) if total_time > 0 else 0
                    app_list.append({
                        'app_name': app_name,
                        'time_seconds': time_seconds,
                        'percentage': percentage
                    })
                
                app_list.sort(key=lambda x: x['time_seconds'], reverse=True)
                
                # Clear and show
                console.clear()
                console.print("\n[bold bright_cyan]🚀 App-Time-Tracker[/bold bright_cyan]")
                console.print(f"[dim]Total Time: {format_time(total_time)} | Apps: {len(app_list)}[/dim]\n")
                
                if app_list:
                    table = create_app_table(app_list[:15], show_bars=True)
                    console.print(table)
                else:
                    console.print("[yellow]No tracking data yet[/yellow]")
                
                console.print("\n[dim]Press Ctrl+C to exit | Updates every 3s[/dim]")
                
                time.sleep(3)
        
        except KeyboardInterrupt:
            console.print("\n[yellow]Dashboard stopped.[/yellow]\n")
