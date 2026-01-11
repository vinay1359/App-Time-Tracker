"""
Time CLI Banner and Branding
Professional command-line interface branding
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box

console = Console()


BANNER = r"""
  ████████╗██╗███╗   ███╗███████╗
  ╚══██╔══╝██║████╗ ████║██╔════╝
     ██║   ██║██╔████╔██║█████╗  
     ██║   ██║██║╚██╔╝██║██╔══╝  
     ██║   ██║██║ ╚═╝ ██║███████╗
     ╚═╝   ╚═╝╚═╝     ╚═╝╚══════╝
"""

TAGLINE = "Professional Time Tracking for Developers"
VERSION = "v1.0.0"


def show_banner(mini: bool = False):
    """
    Display the Time banner
    
    Args:
        mini: If True, show compact banner
    """
    if mini:
        text = Text("TIME", style="bold cyan")
    else:
        text = Text(BANNER)
        text.stylize("bold cyan")
    
    # Add tagline
    tagline = Text(f"\n{TAGLINE}", style="dim white")
    version_text = Text(f"{VERSION}", style="dim cyan")
    
    # Create panel
    panel_content = Text()
    panel_content.append(text)
    panel_content.append(tagline)
    panel_content.append("\n")
    panel_content.append(version_text)
    
    panel = Panel(
        panel_content,
        box=box.ROUNDED,
        border_style="cyan",
        padding=(1, 2),
    )
    
    console.print(panel)


if __name__ == "__main__":
    show_banner()
