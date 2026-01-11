"""
Smart command suggestion system with fuzzy matching
Professional error handling for incorrect commands
"""

from difflib import SequenceMatcher
from typing import List, Tuple, Optional
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table

console = Console()


# All available commands with their aliases and descriptions
COMMAND_DATABASE = {
    'start': {
        'aliases': ['begin', 'run'],
        'description': 'Start time tracking',
        'usage': 'time start',
        'category': 'Control'
    },
    'stop': {
        'aliases': ['end', 'quit'],
        'description': 'Stop time tracking',
        'usage': 'time stop',
        'category': 'Control'
    },
    'pause': {
        'aliases': ['hold', 'suspend'],
        'description': 'Pause time tracking',
        'usage': 'time pause',
        'category': 'Control'
    },
    'resume': {
        'aliases': ['continue', 'unpause'],
        'description': 'Resume time tracking',
        'usage': 'time resume',
        'category': 'Control'
    },
    'status': {
        'aliases': ['info', 'current'],
        'description': 'Show current tracking status',
        'usage': 'time status',
        'category': 'Information'
    },
    'today': {
        'aliases': ['now', 'daily'],
        'description': "Show today's tracking summary",
        'usage': 'time today',
        'category': 'Information'
    },
    'history': {
        'aliases': ['past', 'log'],
        'description': 'Show historical tracking data',
        'usage': 'time history [date]',
        'category': 'Information'
    },
    'report': {
        'aliases': ['stats', 'analytics'],
        'description': 'Generate usage reports',
        'usage': 'time report [--days N]',
        'category': 'Information'
    },
    'export': {
        'aliases': ['save', 'backup'],
        'description': 'Export tracking data to file',
        'usage': 'time export [--format json|csv]',
        'category': 'Data'
    },
    'help': {
        'aliases': ['--help', '-h'],
        'description': 'Show detailed help information',
        'usage': 'time help',
        'category': 'Help'
    },
    'version': {
        'aliases': ['--version', '-v'],
        'description': 'Show version information',
        'usage': 'time version',
        'category': 'Help'
    }
}


def calculate_similarity(s1: str, s2: str) -> float:
    """Calculate similarity ratio between two strings"""
    return SequenceMatcher(None, s1.lower(), s2.lower()).ratio()


def find_similar_commands(input_cmd: str, threshold: float = 0.5) -> List[Tuple[str, float]]:
    """Find similar commands based on input"""
    suggestions = []
    
    for cmd, data in COMMAND_DATABASE.items():
        # Check main command
        similarity = calculate_similarity(input_cmd, cmd)
        if similarity >= threshold:
            suggestions.append((cmd, similarity))
        
        # Check aliases
        for alias in data.get('aliases', []):
            alias_similarity = calculate_similarity(input_cmd, alias)
            if alias_similarity >= threshold:
                existing = next((s for s in suggestions if s[0] == cmd), None)
                if existing:
                    idx = suggestions.index(existing)
                    suggestions[idx] = (cmd, max(existing[1], alias_similarity))
                else:
                    suggestions.append((cmd, alias_similarity))
    
    # Sort by similarity (highest first)
    suggestions.sort(key=lambda x: x[1], reverse=True)
    return suggestions[:5]


def suggest_command(unknown_cmd: str):
    """Display helpful suggestions when user enters unknown command"""
    console.print(f"\n[red]Error:[/red] Unknown command '[yellow]{unknown_cmd}[/yellow]'\n")
    
    # Find similar commands
    suggestions = find_similar_commands(unknown_cmd, threshold=0.4)
    
    if suggestions:
        console.print("[cyan]Did you mean:[/cyan]\n")
        
        table = Table(show_header=False, show_edge=False, padding=(0, 2), box=None)
        table.add_column(style="cyan", width=15)
        table.add_column(width=50)
        
        for cmd, score in suggestions[:3]:
            data = COMMAND_DATABASE.get(cmd, {})
            description = data.get('description', '')
            table.add_row(cmd, description)
        
        console.print(table)
        console.print()
    
    console.print("[dim]Run 'time help' to see all available commands[/dim]\n")


def show_command_categories():
    """Display all commands organized by category"""
    console.print("\n[bold cyan]Available Commands[/bold cyan]\n")
    
    # Group commands by category
    categories = {}
    for cmd, data in COMMAND_DATABASE.items():
        category = data.get('category', 'Other')
        if category not in categories:
            categories[category] = []
        categories[category].append((cmd, data))
    
    # Define category order
    category_order = ['Control', 'Information', 'Data', 'Help']
    
    for category_name in category_order:
        if category_name not in categories:
            continue
            
        console.print(f"[bold]{category_name}[/bold]")
        
        for cmd, data in sorted(categories[category_name]):
            description = data.get('description', '')
            console.print(f"  [cyan]{cmd:12}[/cyan] {description}")
        
        console.print()


if __name__ == "__main__":
    # Test the suggestion system
    test_commands = ['stat', 'strt', 'histry']
    
    for test_cmd in test_commands:
        suggest_command(test_cmd)
        print("=" * 60)
