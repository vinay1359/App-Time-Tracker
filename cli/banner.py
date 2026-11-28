"""
Banner and Branding for Trackly
"""

import sys
import platform
from rich.console import Console
VERSION = "1.2.0"
APP_NAME = "Trackly"
TAGLINE = "Private app time tracking for Windows and Linux"

# Configure console with UTF-8 encoding for Windows
if platform.system() == 'Windows':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

console = Console(legacy_windows=False, highlight=False)


def show_banner():
    """Display the Trackly banner"""
    console.print()
    art = [
        " _______             _    _       ",
        "|__   __|           | |  | |      ",
        "   | |_ __ __ _  ___| | _| |_   _ ",
        "   | | '__/ _` |/ __| |/ / | | | |",
        "   | | | | (_| | (__|   <| | |_| |",
        "   |_|_|  \\__,_|\\___|_|\\_\\_|\\__, |",
        "                              __/ |",
        "                             |___/ ",
    ]
    for line in art:
        console.print(f"[cyan bold]{line}[/cyan bold]")
    console.print(f"[bold]{APP_NAME}[/bold] [dim]v{VERSION}[/dim]")
    console.print(f"[dim]{TAGLINE}[/dim]")
    console.print()


def show_version():
    """Show version information"""
    console.print(f"\n[cyan bold]{APP_NAME} v{VERSION}[/cyan bold]")
    console.print(f"[dim]{TAGLINE}[/dim]\n")
