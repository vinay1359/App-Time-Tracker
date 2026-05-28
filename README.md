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
- **Manual Corrections** - Add or subtract time when automatic tracking needs adjustment
- **JSON and CSV Export** - Move your data into spreadsheets or other tools
- **Readable Terminal UX** - Short commands, focused help, and no account setup
- **Efficient Performance** - Low resource usage with periodic local saves
- **Safe Operations** - Clear warnings and easy stop mechanisms
- **Cross-Platform** - Works on both Windows and Linux systems

---

## Quick Start

### Prerequisites

- Python 3.10 or higher
- Windows or Linux operating system
- pip (Python package manager)
- **Linux only**: xdotool and xprop for X11 window tracking; xprintidle is optional for idle detection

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

# On Linux/macOS:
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

### History and Reports

| Command | Description |
|---------|-------------|
| `trackly today` | View today's activity summary |
| `trackly history` | List all tracked dates |
| `trackly history DATE` | View specific date (YYYY-MM-DD format) |
| `trackly summary` | Show summary by application (all time) |

### Data Management

| Command | Description |
|---------|-------------|
| `trackly export` | Export all data to JSON |
| `trackly export --csv` | Export all data to CSV |
| `trackly import-csv FILE` | Import CSV data |
| `trackly privacy` | Show or change title tracking mode |
| `trackly idle` | Show or change idle detection |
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
# Method 1: Using the CLI (recommended)
trackly stop

# Method 2: Using Task Manager (Windows)
# Find "pythonw.exe" or "trackly_daemon" process and end it

# Method 3: Using kill command (Linux)
# Find the process ID and use: kill <PID>
```

### Background Process Behavior

- Runs as a detached Python process
- Monitors the active window every 2 seconds
- Automatically saves data every 10 seconds
- Low CPU usage (approximately 0.1%)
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
# Shows: Tracking active, current app, and time statistics

# View today's activity
trackly today
# Displays breakdown by application with time spent

# Stop tracking
trackly stop
# Shows session summary and saves data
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

### Exporting Data

```bash
# Export to default filename
trackly export

# Export to custom filename
trackly export my_data.json

# Export CSV for spreadsheets
trackly export --csv my_data.csv

# Import a Trackly CSV export
trackly import-csv my_data.csv
```

### Privacy and Accuracy Controls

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

# Add or subtract manual time
trackly adjust "Visual Studio Code" 30m
trackly adjust "Google Chrome" -15m 2026-05-28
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
|   `-- platform_utils.py    # Cross-platform utilities
|-- cli/
|   |-- __init__.py
|   |-- commands.py          # Command implementation
|   |-- formatters.py        # Output formatting utilities
|   `-- banner.py            # Version and branding
|-- trackly.py               # Main CLI entry point
|-- trackly_daemon.py        # Background daemon process
|-- backend/tray_icon.py     # Optional system tray (pystray)
|-- setup.py                 # Package configuration
|-- requirements.txt         # Python dependencies
|-- README.md                # This file
`-- LINUX_GUIDE.md           # Linux-specific instructions
```

---

## Privacy and Data Security

### What We Track

- Application names (e.g., "Chrome", "VS Code")
- Time spent in each application
- Application names by default
- Window titles only when the user enables `browser-tabs` or `titles` privacy mode
- Session start and stop times

### What We DON'T Track

- Keystrokes or mouse movements
- Screen content or screenshots
- Network activity or websites visited
- File access or modifications
- No data is ever sent to external servers

### Data Storage

- **Location**: 
  - Windows: `%LOCALAPPDATA%\Trackly\data\`
  - Linux: `~/.local/share/trackly/data/`
- **Format**: JSON files (one file per day)
- **Access**: Only you have access on your local machine
- **Deletion**: You can delete the entire folder at any time


## Development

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

### Code Quality Standards

- **Modular Architecture**: Clear separation between tracking, storage, and CLI layers
- **Comprehensive Error Handling**: Try-catch blocks for all critical operations
- **Type Annotations**: Full type hints for better maintainability
- **Documentation**: Docstrings for all functions and classes
- **Security**: Input validation and sanitization throughout

---

## Troubleshooting

### "Command not found: trackly"

```bash
# Reinstall in editable mode
pip install -e .

# Verify Python scripts directory is in PATH
# Windows: Check if venv\Scripts is in PATH
# Linux: Check if ~/.local/bin is in PATH
```

### Tracker Won't Stop

```bash
# Windows: Force stop via Task Manager
# 1. Press Ctrl+Shift+Esc
# 2. Find "pythonw.exe" with "trackly" in command line
# 3. Right-click and select "End Task"

# Linux: Force stop via terminal
pkill -f trackly_daemon
```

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

## Roadmap

**Current Version: 1.2.0**

**Completed Features:**
- Cross-platform support (Windows and Linux)
- Background tracking with daemon process
- System tray icon with session time and quick-open summary in CMD/terminal
- App-only tracking mode by default
- Optional browser-title tracking
- Idle detection with configurable threshold
- Manual time corrections
- CSV import/export
- Local data storage with JSON format
- CLI commands for all basic operations
- Security hardening and input validation

### Updating to this version

From the project folder (with your virtual environment activated):

```bash
git pull
pip install -r requirements.txt
pip install -e .
```

Verify:

```bash
trackly version
# Should show 1.2.0

trackly start
# Close the terminal; confirm the tray icon appears and the menu opens today's summary.

trackly stop
```

**Future Enhancements:**
- Redaction rules for private titles, domains, document names, or keywords
- Category tagging for applications
- Productivity scoring and insights
- Weekly and monthly reports
- Custom time goals and alerts
- Autostart setup during installation
- Optional encrypted local storage
- Packaged Windows installer with uninstall support
- Automated tests and dependency security checks in CI
- macOS support
- Local web dashboard for visualization

---

## Support

For issues, questions, or feature requests, please use the GitHub Issues page.

---

**Trackly** - Private app time tracking for Windows and Linux

Made for developers who value their privacy and want complete control over their data.

**Note**: This software is provided as-is for personal and development use. Always review the code before running tracking software on your system.
