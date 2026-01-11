#!/usr/bin/env python3
"""
Time - Professional Time Tracking for Developers
Main entry point for the command-line interface

Supports both interactive dashboard and command-based usage
"""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import click
from rich.console import Console

# Import backend components
from backend.tracker import BackendTracker, DataManager

# Import CLI components
from cli.dashboard import LiveDashboard, MinimalDashboard
from cli.commands import CommandHandler
from cli.views import HelpView

console = Console()


# Global instances
tracker = None
data_manager = None
command_handler = None


def initialize():
    """Initialize tracker and data manager"""
    global tracker, data_manager, command_handler
    
    if tracker is None:
        try:
            data_manager = DataManager()
            tracker = BackendTracker(console_mode=True)
            command_handler = CommandHandler(tracker, data_manager)
        except Exception as e:
            console.print(f"[red]✗ Error initializing tracker: {str(e)}[/red]")
            sys.exit(1)


@click.group(invoke_without_command=True)
@click.pass_context
@click.option('--version', is_flag=True, help='Show version and exit')
def cli(ctx, version):
    """
    Time - Professional time tracking for developers
    
    Run without arguments to launch the interactive dashboard.
    Use commands for specific operations.
    """
    if version:
        from cli.banner import VERSION
        console.print(f"\n[cyan]Time {VERSION}[/cyan]")
        console.print("[dim]Professional Time Tracking for Developers[/dim]\n")
        return
    
    # If no subcommand, launch dashboard
    if ctx.invoked_subcommand is None:
        dashboard_command()


@cli.command()
def dashboard():
    """Launch the interactive live dashboard"""
    dashboard_command()


def dashboard_command():
    """Internal dashboard launcher"""
    initialize()
    
    try:
        # Start tracking if not already running
        if not getattr(tracker, 'tracking', False):
            tracker.start_tracking()
        
        # Launch dashboard
        try:
            dash = LiveDashboard(tracker, data_manager)
            dash.run()
        except Exception as e:
            # Fallback to minimal dashboard
            console.print(f"[yellow]Using simplified dashboard mode[/yellow]")
            dash = MinimalDashboard(tracker, data_manager)
            dash.run()
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Dashboard closed[/yellow]\n")
    except Exception as e:
        console.print(f"[red]✗ Dashboard error: {str(e)}[/red]")


@cli.command()
def start():
    """Start time tracking"""
    initialize()
    command_handler.start_tracking()


@cli.command()
def stop():
    """Stop time tracking"""
    initialize()
    command_handler.stop_tracking()


@cli.command()
def pause():
    """Pause time tracking"""
    initialize()
    command_handler.pause_tracking()


@cli.command()
def resume():
    """Resume time tracking"""
    initialize()
    command_handler.resume_tracking()


@cli.command()
def status():
    """Show current tracking status"""
    initialize()
    command_handler.show_status()


@cli.command()
@click.option('--detailed/--simple', default=True, help='Show detailed view with charts')
def today(detailed):
    """Show today's tracking summary"""
    initialize()
    command_handler.show_today(detailed=detailed)


@cli.command()
@click.argument('date', required=False)
def history(date):
    """
    Show historical tracking data
    
    DATE: Optional date in YYYY-MM-DD format. If not provided, shows available dates.
    """
    initialize()
    command_handler.show_history(date)


@cli.command()
def goals():
    """View and manage goals and limits"""
    initialize()
    command_handler.show_goals()


@cli.command()
@click.option('--days', default=7, help='Number of days to include in report')
def reports(days):
    """Generate usage reports"""
    initialize()
    command_handler.generate_report(days=days)


@cli.command()
@click.option('--format', type=click.Choice(['json', 'csv']), default='json', help='Export format')
@click.option('--output', help='Output file path')
def export(format, output):
    """Export tracking data to file"""
    initialize()
    command_handler.export_data(format=format, output_file=output)


@cli.command()
def help():
    """Show detailed help information"""
    HelpView.render()


# Alternative: Run as standalone without click (for exe compatibility)
def main_standalone():
    """Standalone entry point without click dependencies"""
    from cli.command_suggestions import suggest_command
    
    initialize()
    
    if len(sys.argv) == 1:
        # No arguments - launch dashboard
        dashboard_command()
    else:
        # Parse simple commands
        cmd = sys.argv[1].lower()
        
        if cmd == 'start':
            command_handler.start_tracking()
        elif cmd == 'stop':
            command_handler.stop_tracking()
        elif cmd == 'pause':
            command_handler.pause_tracking()
        elif cmd == 'resume':
            command_handler.resume_tracking()
        elif cmd == 'status':
            command_handler.show_status()
        elif cmd == 'today':
            command_handler.show_today()
        elif cmd == 'history':
            date = sys.argv[2] if len(sys.argv) > 2 else None
            command_handler.show_history(date)
        elif cmd == 'goals':
            command_handler.show_goals()
        elif cmd == 'reports':
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
            command_handler.generate_report(days=days)
        elif cmd == 'export':
            format_type = sys.argv[2] if len(sys.argv) > 2 else 'json'
            output_file = sys.argv[3] if len(sys.argv) > 3 else None
            command_handler.export_data(format=format_type, output_file=output_file)
        elif cmd in ['help', '--help', '-h']:
            HelpView.render()
        elif cmd in ['version', '--version', '-v']:
            from cli.banner import VERSION
            console.print(f"\nTime {VERSION}")
            console.print("Professional Time Tracking for Developers\n")
        elif cmd == 'dashboard':
            dashboard_command()
        else:
            # Unknown command - show smart suggestions
            suggest_command(cmd)


def main():
    """Main entry point"""
    try:
        # Use standalone mode for better command suggestions
        main_standalone()
    except SystemExit:
        pass
    except Exception as e:
        console.print(f"[red]✗ Error: {str(e)}[/red]")
        sys.exit(1)


if __name__ == '__main__':
    main()
