# Trackly

**Local-first app time tracking from the terminal**

Trackly is a small command-line app that tracks how long you spend in desktop applications. It runs locally on Windows and Linux, stores data on your machine, and defaults to app-only tracking so private window titles are not saved.

For Linux users, please see [LINUX_GUIDE.md](LINUX_GUIDE.md) for detailed installation instructions.

---

## Features

- **Background Tracking** - Continues running even after CLI window closes
- **System Tray (Windows & Linux)** - After `trackly start`, a tray icon shows session uptime (tooltip on hover) and can open **today's summary** or **status** in a new CMD or terminal window
- **Privacy First** - All data stays on your machine with zero telemetry
- **App-Only Tracking by Default** - Stores application names without private window titles
- **Idle Detection** - Excludes inactive time after a configurable threshold
- **Clean Command-Line Interface** - Short commands, readable tables, and focused help
- **Persistent History** - Track your activity across all sessions
- **Week, Month, and Range Reports** - See recent totals without date math
- **Daily Goals** - Set goals like `coding 4h` and see progress in `trackly today`
- **Category Grouping** - Group apps into categories such as coding, design, or communication
- **Streak Tracking** - See consecutive days with tracked activity
- **Autostart on Login** - Start tracking automatically when you sign in
- **Manual Corrections** - Add or subtract time when automatic tracking needs adjustment
- **JSON and CSV Export** - Move your data into spreadsheets or other tools
- **Readable Terminal UX** - Short commands, focused help, and no account setup
- **Efficient Performance** - Low resource usage with periodic local saves
- **Safe Operations** - Clear warnings and easy stop mechanisms
- **Cross-Platform** - Works on both Windows and Linux systems

---

## Quick Start

### Prerequisites

- Python 3.11 or higher
- Windows or Linux operating system
- pip (Python package manager)
- **Linux only**: xdotool and xprop for X11 window tracking; xprintidle is optional for idle detection

On Wayland, the collector supports Sway and Hyprland. GNOME and KDE Wayland
sessions are not supported by the current collector. macOS is not supported.

### Installation

**Step 1: Clone or Download the Repository**

```bash
# Clone the repository
git clone https://github.com/vinay1359/App-Time-Tracker.git
cd App-Time-Tracker

# Or navigate to the downloaded folder
cd path/to/App-Time-Tracker
```

**Step 2: Create a Virtual Environment (Recommended)**

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# On Windows (CMD):
venv\Scripts\activate.bat

# On Linux:
source venv/bin/activate
```

**Step 3: Install Dependencies**

```bash
pip install -r requirements.txt
```

**Step 4: Install in Development Mode**

```bash
pip install -e .
```

**Step 5: Verify Installation**

```bash
trackly --version
```

---

## Available Commands

### Core Commands

| Command | Description |
|---------|-------------|
| `trackly start` | Start background tracking |
| `trackly stop` | Stop tracking completely |
| `trackly status` | Check if tracking is active |
| `trackly help` | Show all available commands |
| `trackly help COMMAND` | Explain one command with examples |
| `trackly --version` | Show the installed version |

### History and Reports

| Command | Description |
|---------|-------------|
| `trackly today` | View today's activity summary |
| `trackly week` | View activity from Monday through today |
| `trackly month` | View activity from the first of this month through today |
| `trackly report --last 7d` | View a flexible range report |
| `trackly report --from 2026-05-01 --to 2026-05-28` | View an inclusive date range |
| `trackly history` | List all tracked dates |
| `trackly history DATE` | View specific date (YYYY-MM-DD format) |
| `trackly summary` | Show summary by application (all time) |
| `trackly streak` | Show consecutive tracked days |

### Goals and Categories

| Command | Description |
|---------|-------------|
| `trackly goals` | Show daily goal progress |
| `trackly goals set coding 4h` | Set a daily category/app/total goal |
| `trackly goals remove coding` | Remove one goal |
| `trackly goals clear` | Remove all goals |
| `trackly categories` | Show configured app categories |
| `trackly categories set coding "Visual Studio Code" PyCharm Neovim` | Define a category |
| `trackly categories add coding Vim` | Add apps to a category |
| `trackly categories remove coding` | Remove a category |

### Data Management

| Command | Description |
|---------|-------------|
| `trackly export` | Export all data to JSON |
| `trackly export --csv` | Export all data to CSV |
| `trackly import-csv FILE` | Import CSV data |
| `trackly privacy` | Show or change title tracking mode |
| `trackly idle` | Show or change idle detection |
| `trackly autostart` | Show autostart status |
| `trackly autostart on` | Start Trackly automatically on login |
| `trackly autostart off` | Remove the login startup entry |
| `trackly adjust APP TIME` | Manually correct tracked time |
| `trackly clear` | Clear all history (requires confirmation) |
| `trackly sysinfo` | Show system and platform information |

Every command supports focused help:

```bash
trackly help start
trackly help export
trackly privacy --help
```

---

## Background Tracking

**Important**: Once you run `trackly start`, the tracker will continue running in the background even if you close the terminal window.

### Checking Running Status

```bash
trackly status
# Output: Tracking active (running for 2h 34m)
```

### Stopping the Tracker

```bash
# Stop cooperatively and save the final totals
trackly stop
```

The tray menu also has **Stop Tracking**. Do not end arbitrary Python processes.
Forced termination can lose activity since the last successful checkpoint.

### Background Process Behavior

- Runs as a detached Python process
- Monitors the active window every 2 seconds
- Automatically saves data every 10 seconds
- CPU usage depends on the desktop, platform tools, and active applications.
- **Tray icon** (when `pystray` and `Pillow` are installed): look in the **notification area** (near the clock). Hover to see session time and today's total; **right-click** the icon for a menu, or **double-click** the default item to open today's summary in a new CMD (Windows) or terminal (Linux). On Linux, GTK/AppIndicator packages may be required (see [LINUX_GUIDE.md](LINUX_GUIDE.md)).
- Data stored locally at:
  - **Windows**: `%LOCALAPPDATA%\Trackly\data\`
  - **Linux**: `~/.local/share/trackly/data/`

---

## Usage Examples

### Basic Workflow

```bash
# Start tracking
trackly start

# Check current status
trackly status
# Shows process uptime and the latest saved daily totals

# View today's activity
trackly today
# Displays breakdown by application with time spent

# View broader reports
trackly week
trackly month
trackly report --last 7d

# Stop tracking
trackly stop
# Saves data and shows process uptime plus today's usage
```

### Viewing Historical Data

```bash
# List all available dates
trackly history

# View activity for a specific date
trackly history 2026-01-15

# View all-time summary by application
trackly summary
```

### Goals, Categories, and Streaks

```bash
# Show the default categories
trackly categories

# Define a custom category
trackly categories set coding "Visual Studio Code" PyCharm Neovim

# Set daily goals
trackly goals set coding 4h
trackly goals set total 8h

# View goal progress
trackly today
trackly goals

# See consecutive tracked days
trackly streak
```

### Exporting Data

```bash
# Export to default filename
trackly export

# Export to custom filename
trackly export my_data.json

# Export CSV for spreadsheets
trackly export --csv my_data.csv

# Import a Trackly CSV export
trackly stop
trackly import-csv my_data.csv
```

Imports add to existing totals. Importing the same file twice adds its time twice.
Exports use saved checkpoints, so stop tracking first if you need final totals.
JSON export is an aggregate export, not a backup of settings or process state.

### Privacy and Accuracy Controls

Stop tracking before importing, correcting, or deleting history. These operations
refuse to run while the daemon owns the data, so its next save cannot undo your changes.

Privacy and idle changes apply when tracking next starts. If tracking is active,
run `trackly stop` and `trackly start` after changing those settings.
Switching privacy modes does not remove titles already stored in history.

Idle detection defaults to a five-minute threshold and counts that initial grace
period. Thresholds accept 30 seconds through 24 hours. If the platform cannot
report idle time, Trackly cannot exclude it.

```bash
# Default: store only application names
trackly privacy app-only

# Optional: store browser window titles only for browser tab context
trackly privacy browser-tabs

# Optional: store all active window titles
trackly privacy titles

# Show idle settings
trackly idle

# Exclude idle time after 10 minutes
trackly idle threshold 10m

# Stop before changing history
trackly stop

# Add or subtract manual time
trackly adjust "Visual Studio Code" 30m
trackly adjust "Google Chrome" -15m 2026-05-28

# Start Trackly automatically on login
trackly autostart on

# Turn login autostart off
trackly autostart off
```

---

## Project Structure

```
App-Time-Tracker/
|-- backend/
|   |-- __init__.py
|   |-- tracker.py           # Core tracking engine
|   |-- storage.py           # Data persistence layer
|   |-- process_manager.py   # Background process management
|   |-- config.py            # Validated persistent settings
|   |-- file_lock.py         # OS-backed ownership and settings locks
|   |-- file_utils.py        # Atomic file replacement
|   |-- autostart.py         # Login startup entries
|   |-- tray_icon.py         # Optional system tray
|   `-- platform_utils.py    # Cross-platform utilities
|-- cli/
|   |-- __init__.py
|   |-- commands.py          # Command implementation
|   |-- formatters.py        # Output formatting utilities
|   `-- banner.py            # Version and branding
|-- trackly.py               # Main CLI entry point
|-- trackly_daemon.py        # Background daemon process
|-- pyproject.toml           # Package configuration
|-- setup.py                 # Compatibility shim
|-- requirements.txt         # Python dependencies
|-- tests/                   # Regression tests
|-- .github/workflows/       # CI and PyPI publishing workflows
|-- README.md                # This file
|-- LINUX_GUIDE.md           # Linux-specific instructions
```

---

## Privacy and Data Security

### What We Track

- Application names (e.g., "Chrome", "VS Code")
- Time spent in each application
- Window titles only when the user enables `browser-tabs` or `titles` privacy mode
- Latest daemon start and stop times in process state, not a session timeline
- Local settings for privacy mode, categories, goals, and idle detection
- A separate login startup file when autostart is enabled

### What We DON'T Track

- Keystrokes or mouse movements
- Screen content or screenshots
- Network traffic or browser URL history. Opt-in titles can still reveal website or document names.
- File access or modifications
- No data is ever sent to external servers

### Data Storage

- **Location**: 
  - Windows: `%LOCALAPPDATA%\Trackly\data\`
  - Linux: `~/.local/share/trackly/data/`
- **Format**: JSON files (one file per day)
- **Access**: Records are not encrypted. Anyone with access to your account or backups can read them.
- **Settings**: `config.json` is in the parent of the `data` directory.
- **Deletion**: Stop tracking first, then use `trackly clear` to delete history.
  Settings and login startup entries are separate.

### Tracking limits and recovery

- Python 3.10 is no longer supported. Patched Pillow releases require Python 3.11+.
- Tracking estimates foreground application usage, not human attention.
- Long gaps between samples are excluded. With the default sampling interval,
  a gap longer than 10 seconds is not counted as active work.
- Idle detection depends on the platform. X11 needs `xprintidle`; Wayland idle
  detection remains limited.
- Unreadable or corrupt history and settings produce an error instead of being
  silently replaced. Stop tracking and restore the affected file from a backup.
- `trackly status` shows reported tracking/save errors. A failed stop does not
  claim that unsaved time was stored.
- Checkpoints normally save every 10 seconds. A forced kill or power loss can
  lose activity since the last successful checkpoint.
- Stop a running older version before upgrading. Shutdown is cooperative; an
  unresponsive process is not force-killed after the stop timeout.
- CSV import saves one day at a time. If a later save fails, earlier days can
  already be imported. Check history before retrying a failed import.


## Development

### Fork and Run Locally

```bash
# Fork the repository on GitHub, then clone your fork
git clone https://github.com/YOUR_USERNAME/App-Time-Tracker.git
cd App-Time-Tracker

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows PowerShell
# source venv/bin/activate    # Linux

# Install the local CLI and development tools
pip install -e ".[dev]"
python -m pytest
python -m ruff check . --select E9,F63,F7,F82

# Verify the app
trackly help
trackly sysinfo
trackly start
trackly status
trackly stop
```

### Running from Source

```bash
# Activate virtual environment
source venv/bin/activate  # Linux
.\venv\Scripts\Activate.ps1  # Windows

# Run directly
python trackly.py start

# Or use the installed command
trackly start
```


## Troubleshooting

### "Command not found: trackly"

```bash
# Reinstall in editable mode
pip install -e .

# Verify Python scripts directory is in PATH
# Windows: Check if venv\Scripts is in PATH
# Linux: Check if venv/bin is in PATH, or ~/.local/bin for a user installation
```

### Tracker Won't Stop

```bash
trackly status
trackly stop
```

A stop timeout reports failure after five seconds. It does not force-kill the
process or confirm that pending data was saved. Check the reported error and
storage permissions before retrying.

If forced termination is unavoidable, inspect the exact PID and command line
first. End only the Trackly daemon for this installation. Task Manager's
**End Task** and Linux `kill -9` bypass saving and can lose pending activity.

### Data Not Saving

```bash
# Check if data directory exists and has permissions
# Windows:
dir %LOCALAPPDATA%\Trackly

# Linux:
ls -la ~/.local/share/trackly
```

### High CPU Usage

This should not happen under normal circumstances. If it does:

```bash
# Stop the tracker
trackly stop

# Restart it
trackly start

# If the issue persists, check for conflicting processes
```

---

## Design Philosophy

1. **Privacy First**: No telemetry, no external connections, complete data ownership
2. **Developer-Friendly**: Clean CLI, scriptable commands, extensible architecture
3. **Transparency**: Open source code that's easy to read and understand
4. **Reliability**: Robust error handling and safe background processes
5. **Simplicity**: Minimal configuration with sensible defaults

---

## License

GNU General Public License v3.0

See [LICENSE](LICENSE) file for complete details.

---

## Contributing

Contributions are welcome! Here's how you can help:

- Report bugs via GitHub Issues
- Suggest new features or improvements
- Submit pull requests with bug fixes or enhancements
- Improve documentation
- Share your experience and use cases

---

**Future Enhancements:**
- Redaction rules for private titles, domains, document names, or keywords
- Productivity scoring and insights
- Goal notifications and reminders
- Optional encrypted local storage
- Packaged Windows installer with uninstall support
- macOS support
- Local web dashboard for visualization

---

## Support

For issues, questions, or feature requests, please use the GitHub Issues page.

---

**Trackly** - Private app time tracking for Windows and Linux

Made for developers who value their privacy and want complete control over their data.

**Note**: This software is provided as-is for personal and development use. Always review the code before running tracking software on your system.
