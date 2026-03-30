#!/usr/bin/env python3
"""
Trackly - Professional Time Tracking for Developers
Main entry point for the command-line interface

A clean, private, and professional time-tracking tool that runs in the background.
"""

import sys
import os
import platform
from pathlib import Path
from typing import Optional

# Configure UTF-8 encoding for Windows console
if platform.system() == 'Windows':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# Import backend components
from backend.tracker import TimeTracker
from backend.storage import DataStorage
from backend.process_manager import ProcessManager

# Import CLI components
from cli.commands import CommandHandler
from cli.banner import show_banner, VERSION

console = Console(force_terminal=True, legacy_windows=False)


def parse_args() -> tuple[str, list[str]]:
    """Parse command line arguments"""
    if len(sys.argv) < 2:
        return "help", []
    
    command = sys.argv[1].lower()
    args = sys.argv[2:] if len(sys.argv) > 2 else []
    return command, args


def main():
    """Main entry point for Trackly"""
    try:
        command, args = parse_args()
        
        # Initialize components
        storage = DataStorage()
        tracker = TimeTracker(storage)
        process_mgr = ProcessManager()
        handler = CommandHandler(tracker, storage, process_mgr)
        
        # Route commands
        if command in ["start", "begin", "run"]:
            handler.start()
        
        elif command in ["stop", "end", "quit"]:
            handler.stop()
        
        elif command in ["status", "info", "check"]:
            handler.status()
        
        elif command in ["today", "now"]:
            handler.today()
        
        elif command in ["history", "past", "log"]:
            date = args[0] if args else None
            handler.history(date)
        
        elif command in ["summary", "stats"]:
            handler.summary()
        
        elif command in ["export", "save"]:
            output_file = args[0] if args else None
            handler.export(output_file)
        
        elif command in ["clear", "reset"]:
            handler.clear()
        
        elif command in ["sysinfo", "system", "platform"]:
            handler.sysinfo()
        
        elif command in ["help", "--help", "-h"]:
            handler.help()
        
        elif command in ["version", "--version", "-v"]:
            show_banner()
            console.print(f"\n[cyan bold]Trackly v{VERSION}[/cyan bold]")
            console.print("[dim]Professional Time Tracking for Developers[/dim]\n")
        
        else:
            # Unknown command - show suggestion
            console.print(f"\n[red]✗ Unknown command:[/red] [yellow]{command}[/yellow]\n")
            suggest_command(command)
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]\n")
        sys.exit(0)
    
    except Exception as e:
        console.print(f"\n[red bold]✗ Error:[/red bold] {str(e)}\n")
        console.print("[dim]Run 'trackly help' for usage information[/dim]\n")
        sys.exit(1)


def suggest_command(cmd: str):
    """Suggest similar commands for typos"""
    from difflib import get_close_matches
    
    valid_commands = [
        "start", "stop", "status", "today", "history", 
        "summary", "export", "clear", "sysinfo", "help", "version"
    ]
    
    suggestions = get_close_matches(cmd, valid_commands, n=3, cutoff=0.6)
    
    if suggestions:
        console.print("[cyan]Did you mean:[/cyan]\n")
        for suggestion in suggestions:
            console.print(f"  [green]trackly {suggestion}[/green]")
        console.print()
    
    console.print("[dim]Run 'trackly help' to see all available commands[/dim]\n")


if __name__ == "__main__":
    main()
