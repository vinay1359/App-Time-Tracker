"""
Banner and Branding for Trackly
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

VERSION = "1.1.0"
APP_NAME = "Trackly"
TAGLINE = "Professional Time Tracking for Developers"

console = Console()


def show_banner():
    """Display the Trackly banner"""
    banner_text = Text()
    banner_text.append("╔═══════════════════════════════════╗\n", style="cyan bold")
    banner_text.append("║                                   ║\n", style="cyan bold")
    banner_text.append("║         ", style="cyan bold")
    banner_text.append("T R A C K L Y", style="cyan bold")
    banner_text.append("         ║\n", style="cyan bold")
    banner_text.append("║                                   ║\n", style="cyan bold")
    banner_text.append("╚═══════════════════════════════════╝", style="cyan bold")
    
    console.print()
    console.print(banner_text)
    console.print(f"  {TAGLINE}", style="dim italic", justify="center")
    console.print(f"  Version {VERSION}", style="dim", justify="center")
    console.print()


def show_version():
    """Show version information"""
    console.print(f"\n[cyan bold]{APP_NAME} v{VERSION}[/cyan bold]")
    console.print(f"[dim]{TAGLINE}[/dim]\n")
