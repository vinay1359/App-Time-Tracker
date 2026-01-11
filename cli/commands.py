"""
Command handlers for CLI operations
Implements all command-line operations for Time
"""

import sys
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from rich.console import Console
from rich.prompt import Confirm, Prompt

from .views import TodayView, HistoryView, GoalsView, ReportsView, HelpView
from .formatters import format_time

console = Console()


class CommandHandler:
    """Handles all CLI commands"""
    
    def __init__(self, tracker, data_manager):
        """
        Initialize command handler
        
        Args:
            tracker: BackendTracker instance
            data_manager: DataManager instance
        """
        self.tracker = tracker
        self.data_manager = data_manager
    
    def start_tracking(self):
        """Start the time tracker"""
        if hasattr(self.tracker, 'tracking') and self.tracker.tracking:
            console.print("[yellow]Warning: Tracking is already running[/yellow]")
            return
        
        try:
            self.tracker.start_tracking()
            console.print("[green]Tracking started successfully[/green]")
            console.print("[dim]Run 'time' to open the live dashboard[/dim]")
        except Exception as e:
            console.print(f"[red]Error starting tracker: {str(e)}[/red]")
    
    def stop_tracking(self):
        """Stop the time tracker"""
        if hasattr(self.tracker, 'tracking') and not self.tracker.tracking:
            console.print("[yellow]⚠️  Tracking is not running[/yellow]")
            return
        
        try:
            self.tracker.stop()
            console.print("[green]✓ Tracking stopped[/green]")
        except Exception as e:
            console.print(f"[red]✗ Error stopping tracker: {str(e)}[/red]")
    
    def pause_tracking(self):
        """Pause time tracking"""
        try:
            self.tracker.toggle_pause()
            
            if hasattr(self.tracker, 'paused'):
                if self.tracker.paused:
                    console.print("[yellow]⏸️  Tracking paused[/yellow]")
                else:
                    console.print("[green]▶️  Tracking resumed[/green]")
            else:
                console.print("[green]✓ Pause toggled[/green]")
        
        except Exception as e:
            console.print(f"[red]✗ Error toggling pause: {str(e)}[/red]")
    
    def resume_tracking(self):
        """Resume tracking if paused"""
        try:
            if hasattr(self.tracker, 'paused') and self.tracker.paused:
                self.tracker.toggle_pause()
                console.print("[green]▶️  Tracking resumed[/green]")
            else:
                console.print("[yellow]⚠️  Tracking is not paused[/yellow]")
        except Exception as e:
            console.print(f"[red]✗ Error resuming: {str(e)}[/red]")
    
    def show_status(self):
        """Show current tracking status"""
        console.print("\n[bold cyan]📊 Tracker Status[/bold cyan]\n")
        
        try:
            # Tracking state
            is_tracking = getattr(self.tracker, 'tracking', False)
            is_paused = getattr(self.tracker, 'paused', False)
            
            status_icon = "●" if is_tracking else "○"
            status_text = "Running" if is_tracking else "Stopped"
            status_color = "green" if is_tracking else "red"
            
            console.print(f"  Status: [{status_color}]{status_icon} {status_text}[/{status_color}]")
            
            if is_paused:
                console.print("  [yellow]⏸️  Currently paused[/yellow]")
            
            # Current activity
            current_app = getattr(self.tracker, 'current_app', None)
            current_window = getattr(self.tracker, 'current_window', None)
            
            if current_app and is_tracking and not is_paused:
                console.print(f"  Current App: [cyan]{current_app}[/cyan]")
                if current_window:
                    window_display = current_window[:50] + "..." if len(current_window) > 50 else current_window
                    console.print(f"  Window: [dim]{window_display}[/dim]")
            
            # Today's stats
            data = self.data_manager.get_today_data()
            apps_data = data.get('apps', {})
            total_time = sum(apps_data.values())
            
            console.print(f"\n  Total Today: [bold]{format_time(total_time)}[/bold]")
            console.print(f"  Applications Tracked: [bold]{len(apps_data)}[/bold]")
            
            console.print()
        
        except Exception as e:
            console.print(f"[red]✗ Error getting status: {str(e)}[/red]")
    
    def show_today(self, detailed: bool = True):
        """Show today's tracking data"""
        try:
            data = self.data_manager.get_today_data()
            apps_data = data.get('apps', {})
            
            # Convert to list format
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
            
            # Get current state
            current_app = getattr(self.tracker, 'current_app', None)
            current_window = getattr(self.tracker, 'current_window', None)
            is_paused = getattr(self.tracker, 'paused', False)
            
            # Format for view
            today_data = {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'apps': app_list,
                'total_time': total_time,
                'is_paused': is_paused,
                'current_app': current_app,
                'current_window': current_window
            }
            
            TodayView.render(today_data, detailed=detailed)
        
        except Exception as e:
            console.print(f"[red]✗ Error loading today's data: {str(e)}[/red]")
    
    def show_history(self, date: Optional[str] = None):
        """
        Show historical tracking data
        
        Args:
            date: Date string in YYYY-MM-DD format, or None to show available dates
        """
        try:
            if not date:
                # Show available dates
                dates = self.data_manager.get_all_dates()
                
                if not dates:
                    console.print("\n[yellow]No historical data available yet[/yellow]\n")
                    return
                
                console.print(f"\n[bold cyan]📅 Available Dates ({len(dates)} days)[/bold cyan]\n")
                
                # Group by month
                from collections import defaultdict
                by_month = defaultdict(list)
                
                for date_str in sorted(dates, reverse=True):
                    try:
                        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                        month_key = date_obj.strftime('%Y-%m')
                        by_month[month_key].append(date_str)
                    except:
                        continue
                
                # Display by month
                for month_key in sorted(by_month.keys(), reverse=True):
                    month_dates = by_month[month_key]
                    month_name = datetime.strptime(month_key, '%Y-%m').strftime('%B %Y')
                    
                    console.print(f"[bold]{month_name}[/bold]")
                    for date_str in sorted(month_dates, reverse=True):
                        console.print(f"  [cyan]{date_str}[/cyan]")
                    console.print()
                
                console.print("[dim]Use 'time history YYYY-MM-DD' to view a specific date[/dim]\n")
                return
            
            # Show specific date
            data = self.data_manager.get_date_data(date)
            
            if not data or not data.get('apps'):
                console.print(f"\n[yellow]No data found for {date}[/yellow]\n")
                return
            
            # Convert to list format
            apps_data = data.get('apps', {})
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
            
            history_data = {
                'date': date,
                'apps': app_list,
                'total_time': total_time
            }
            
            HistoryView.render(history_data, date)
        
        except Exception as e:
            console.print(f"[red]✗ Error loading history: {str(e)}[/red]")
    
    def show_goals(self):
        """Display goals and limits"""
        try:
            goals_data = self.data_manager.get_goals()
            GoalsView.render(goals_data)
        except Exception as e:
            console.print(f"[red]✗ Error loading goals: {str(e)}[/red]")
    
    def generate_report(self, days: int = 7):
        """
        Generate a summary report
        
        Args:
            days: Number of days to include in report
        """
        try:
            console.print(f"\n[dim]Generating {days}-day report...[/dim]\n")
            
            # Get date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days-1)
            
            # Aggregate data
            all_apps = {}
            days_tracked = 0
            total_time = 0
            
            current_date = start_date
            while current_date <= end_date:
                date_str = current_date.strftime('%Y-%m-%d')
                data = self.data_manager.get_date_data(date_str)
                
                if data and data.get('apps'):
                    days_tracked += 1
                    apps = data.get('apps', {})
                    
                    for app_name, time_seconds in apps.items():
                        all_apps[app_name] = all_apps.get(app_name, 0) + time_seconds
                        total_time += time_seconds
                
                current_date += timedelta(days=1)
            
            # Convert to list
            app_list = []
            for app_name, time_seconds in all_apps.items():
                percentage = (time_seconds / total_time * 100) if total_time > 0 else 0
                app_list.append({
                    'app_name': app_name,
                    'time_seconds': time_seconds,
                    'percentage': percentage
                })
            
            report_data = {
                'total_time': total_time,
                'days_tracked': days_tracked,
                'apps': app_list
            }
            
            ReportsView.render_summary(report_data, days=days)
        
        except Exception as e:
            console.print(f"[red]✗ Error generating report: {str(e)}[/red]")
    
    def export_data(self, format: str = 'json', output_file: Optional[str] = None):
        """
        Export tracking data to file
        
        Args:
            format: Export format ('json' or 'csv')
            output_file: Output file path (optional)
        """
        try:
            console.print(f"\n[dim]Exporting data as {format.upper()}...[/dim]\n")
            
            # Get all dates
            dates = self.data_manager.get_all_dates()
            
            if not dates:
                console.print("[yellow]No data to export[/yellow]\n")
                return
            
            # Default output file
            if not output_file:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_file = f"timetracker_export_{timestamp}.{format}"
            
            # Collect all data
            all_data = {}
            for date in dates:
                data = self.data_manager.get_date_data(date)
                if data:
                    all_data[date] = data.get('apps', {})
            
            # Export based on format
            output_path = Path(output_file)
            
            if format.lower() == 'json':
                with open(output_path, 'w') as f:
                    json.dump(all_data, f, indent=2)
                console.print(f"[green]✓ Data exported to {output_path}[/green]")
            
            elif format.lower() == 'csv':
                # Flatten data for CSV
                rows = []
                for date, apps in all_data.items():
                    for app, seconds in apps.items():
                        rows.append({
                            'date': date,
                            'application': app,
                            'time_seconds': seconds,
                            'time_formatted': format_time(seconds)
                        })
                
                with open(output_path, 'w', newline='') as f:
                    if rows:
                        writer = csv.DictWriter(f, fieldnames=['date', 'application', 'time_seconds', 'time_formatted'])
                        writer.writeheader()
                        writer.writerows(rows)
                
                console.print(f"[green]✓ Data exported to {output_path}[/green]")
                console.print(f"[dim]Total records: {len(rows)}[/dim]")
            
            else:
                console.print(f"[red]✗ Unsupported format: {format}[/red]")
                console.print("[dim]Supported formats: json, csv[/dim]")
            
            console.print()
        
        except Exception as e:
            console.print(f"[red]✗ Error exporting data: {str(e)}[/red]")
    
    def show_help(self):
        """Display help information"""
        HelpView.render()
