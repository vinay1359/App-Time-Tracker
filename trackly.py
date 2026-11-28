#!/usr/bin/env python3
"""
Trackly - Private app time tracking for Windows and Linux
Main entry point for the command-line interface

A clean, private, and professional time-tracking tool that runs in the background.
"""

import sys
import platform
from pathlib import Path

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

# Import backend components
from backend.storage import DataStorage
from backend.process_manager import ProcessManager

# Import CLI components
from cli.commands import CommandHandler
from cli.formatters import print_error, escape_text as escape
from cli.banner import show_banner, VERSION

console = Console(legacy_windows=False, highlight=False)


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
        process_mgr = ProcessManager()
        handler = CommandHandler(None, storage, process_mgr)
        
        if args and args[0].lower() in {"--help", "-h", "help"}:
            handler.help(command)
            return

        argument_limits = {
            name: (0, 0) for name in (
                "start", "stop", "status", "today", "week", "month", "summary",
                "streak", "clear", "sysinfo", "version", "--version", "-v",
            )
        }
        argument_limits.update({
            "history": (0, 1), "privacy": (0, 1), "help": (0, 1),
            "--help": (0, 1), "-h": (0, 1), "import-csv": (1, 1),
            "autostart": (0, 1), "adjust": (2, 3),
            "export": (0, 2 if args and args[0] == "--csv" else 1),
        })
        if command in argument_limits:
            minimum, maximum = argument_limits[command]
            if not minimum <= len(args) <= maximum:
                print_error(f"Invalid arguments. Run 'trackly help {command}' for usage")

        # Route commands. Keep the public command set small and predictable.
        if command == "start":
            handler.start()
        
        elif command == "stop":
            handler.stop()
        
        elif command == "status":
            handler.status()
        
        elif command == "today":
            handler.today()

        elif command == "week":
            handler.week()

        elif command == "month":
            handler.month()

        elif command == "report":
            handler.report(args)
        
        elif command == "history":
            date = args[0] if args else None
            handler.history(date)
        
        elif command == "summary":
            handler.summary()

        elif command == "goals":
            handler.goals(args)

        elif command == "categories":
            handler.categories(args)

        elif command == "streak":
            handler.streak()

        elif command == "autostart":
            handler.autostart(args)
        
        elif command == "export":
            if args and args[0].lower() == "--csv":
                output_file = args[1] if len(args) > 1 else None
                handler.export_csv(output_file)
            else:
                output_file = args[0] if args else None
                handler.export(output_file)

        elif command == "import-csv":
            input_file = args[0] if args else None
            handler.import_csv(input_file)

        elif command == "privacy":
            mode = args[0] if args else None
            handler.privacy(mode)

        elif command == "idle":
            handler.idle(args)

        elif command == "adjust":
            handler.adjust(args)
        
        elif command == "clear":
            handler.clear()
        
        elif command == "sysinfo":
            handler.sysinfo()
        
        elif command in ["help", "--help", "-h"]:
            topic = args[0] if args else None
            handler.help(topic)
        
        elif command in ["version", "--version", "-v"]:
            show_banner()
            console.print(f"\n[cyan bold]Trackly v{VERSION}[/cyan bold]")
            console.print("[dim]Private app time tracking for Windows and Linux[/dim]\n")
        
        else:
            # Unknown command - show suggestion
            console.print(f"\n[red]Unknown command:[/red] [yellow]{escape(command)}[/yellow]\n")
            suggest_command(command)
            raise SystemExit(2)
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]\n")
        sys.exit(0)
    
    except Exception as e:
        console.print(f"\n[red bold]Error:[/red bold] {escape(str(e))}\n")
        console.print("[dim]Run 'trackly help' for usage information[/dim]\n")
        sys.exit(1)


def suggest_command(cmd: str):
    """Suggest similar commands for typos"""
    from difflib import get_close_matches
    
    valid_commands = [
        "start", "stop", "status", "today", "history", 
        "week", "month", "report", "summary", "goals", "categories",
        "streak", "autostart", "export", "import-csv", "privacy",
        "idle", "adjust", "clear", "sysinfo", "help", "version"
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
