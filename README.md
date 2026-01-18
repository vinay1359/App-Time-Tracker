# Trackly

**Professional Time Tracking for Developers**

A clean, private, and professional command-line tool for tracking your application usage on **Windows and Linux**. Built for developers who value privacy, simplicity, and control.

> 🐧 **Linux Users**: See [LINUX_GUIDE.md](LINUX_GUIDE.md) for detailed Linux installation instructions.


## ✨ Features

- **🎯 Background Tracking** - Continues running even after CLI window closes
- **🔒 Private by Design** - All data stays on your machine, zero telemetry
- **💻 Clean CLI** - Professional interface with minimal noise
- **📊 Smart History** - Persistent tracking across all sessions
- **⚡ Efficient** - Low resource usage, high accuracy
- **🛡️ Safe** - Clear warnings and easy stop mechanisms

---

## 🚀 Quick Start (Development Mode)

### Prerequisites
- Python 3.8 or higher
- **Windows** or **Linux** OS
- pip (Python package manager)
- **Linux only**: xdotool and xprop (for X11) - see [LINUX_GUIDE.md](LINUX_GUIDE.md)

### Installation

### Installation

**1. Clone or Download**
```bash
# Clone the repository
fork the repo
git clone https://github.com/yourusername/trackly.git
cd trackly

# Or if you downloaded it
cd path/to/trackly  # Linux: cd path/to/trackly
                    # Windows: cd path\to\trackly
```

**2. Create Virtual Environment (Recommended)**
```bash
# Create virtual environment
python -m venv venv  # or python3 -m venv venv on Linux

# Activate it
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (CMD):
venv\Scripts\activate.bat
# Linux/macOS:
source venv/bin/activate
```

**3. Install Dependencies**
```bash
pip install -r requirements.txt
```

**4. Install in Development Mode**
```bash
pip install -e .
```

**5. Verify Installation**
```bash
trackly --version
```

---

## 📖 Commands

### Core Commands

```powershell
trackly start          # Start background tracking
trackly stop           # Stop tracking completely
trackly status         # Check if tracking is active
trackly help           # Show all commands
```

### History & Reports

```powershell
trackly today          # View today's summary
trackly history        # List all tracked dates
trackly history DATE   # View specific date (YYYY-MM-DD)
trackly summary        # Summary by application
```

### Advanced

```powershell
trackly export         # Export data to JSON
trackly clear          # Clear all history (with confirmation)
```

---

## ⚠️ Background Tracking Warning

**IMPORTANT**: Once you run `trackly start`, the tracker will continue running in the background even if you close the terminal window.

### How to Know It's Running
```powershell
trackly status
# Output: ✓ Tracking active (running for 2h 34m)
```

### How to Stop It
```powershell
# Method 1: CLI command (recommended)
trackly stop

# Method 2: Task Manager
# Find "pythonw.exe" or "trackly_daemon" process and end it
```

### Background Process Details
- Runs as a detached Python process
- Monitors active window every 2 seconds
- Stores data locally:
  - **Windows**: `%LOCALAPPDATA%\Trackly\data\` (e.g., `C:\Users\YourName\AppData\Local\Trackly\data\`)
  - **Linux**: `~/.local/share/trackly/data/` (e.g., `/home/username/.local/share/trackly/data/`)
- Automatically saves data every 30 seconds
- Low CPU usage (~0.1%)

---

## 📊 Usage Examples

### Basic Workflow
```powershell
# Start tracking
trackly start
# Output: ✓ Tracking started in background
#         Press Ctrl+Q anytime to stop

# Check status
trackly status
# Output: ✓ Tracking active (running for 15m)
#         Current app: Visual Studio Code (5m 23s)

# View today's summary
trackly today
# Shows breakdown by application with time spent

# Stop tracking
trackly stop
# Output: ✓ Tracking stopped
#         Total session: 1h 23m
```

### Viewing History
```powershell
# List all dates with data
trackly history

# View specific date
trackly history 2026-01-15

# View summary by app
trackly summary
```

### Exporting Data
```powershell
# Export to JSON
trackly export
# Output: Data exported to trackly_export_2026-01-16.json

# Export to specific file
trackly export --output my_data.json
```

---

## 🏗️ Project Structure

```
App-Time-Tracker/
├── backend/
│   ├── __init__.py
│   ├── tracker.py           # Core tracking engine
│   ├── storage.py           # Data persistence layer
│   └── process_manager.py   # Background process management
├── cli/
│   ├── __init__.py
│   ├── commands.py          # Command handlers
│   ├── formatters.py        # Output formatting
│   ├── views.py             # Display components
│   └── banner.py            # Branding and version
├── trackly.py               # Main entry point
├── setup.py                 # Package configuration
├── requirements.txt         # Dependencies
└── README.md               # This file
```

---

## 🔒 Privacy & Data

### What We Track
- Application names (e.g., "Chrome", "VS Code")
- Time spent in each application
- Window titles (optional, can be disabled)
- Session start/stop times

### What We DON'T Track
- ❌ Keystrokes or mouse movements
- ❌ Screen content or screenshots
- ❌ Network activity
- ❌ File access
- ❌ Any data sent to external servers

### Data Storage
- **Location**: 
  - Windows: `%LOCALAPPDATA%\Trackly\data\`
  - Linux: `~/.local/share/trackly/data/`
- **Format**: JSON files (one per day)
- **Access**: Only you, on your machine
- **Deletion**: Delete the folder anytime

---

## 🛠️ Development

### Running from Source
```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Run directly
python trackly.py start

# Or use installed command
trackly start
```

### Code Quality
- **Modular Design**: Separated tracking, storage, and CLI layers
- **Error Handling**: Comprehensive try-catch blocks
- **Type Hints**: Full type annotations for maintainability
- **Documentation**: Docstrings for all functions and classes

### Testing
```powershell
# Run basic tests
python -m pytest tests/

# Check if tracker is working
trackly start
trackly status
trackly stop
```

---

## ❓ Troubleshooting

### "Command not found: trackly"
```powershell
# Reinstall in editable mode
pip install -e .

# Or add to PATH manually
# Add your project's venv\Scripts to PATH
```

### "Tracking won't stop"
```powershell
# Force stop via Task Manager
# 1. Press Ctrl+Shift+Esc
# 2. Find "python.exe" or "trackly"
# 3. Right-click → End Task

# Or use PowerShell
Get-Process python | Where-Object {$_.Path -like "*trackly*"} | Stop-Process -Force
```

### "Data not saving"
```powershell
# Check data directory exists
Test-Path "$env:LOCALAPPDATA\Trackly"

# Check permissions
# Ensure you have write access to %LOCALAPPDATA%
```

### "High CPU usage"
```powershell
# This shouldn't happen, but if it does:
trackly stop
# Then restart
trackly start

# If persists, check for conflicts:
Get-Process python
```

---

## 🎯 Design Philosophy

1. **Privacy First**: No telemetry, no external connections
2. **Developer-Friendly**: Clean CLI, scriptable, extensible
3. **Transparent**: Open source, readable code
4. **Reliable**: Robust error handling, safe background processes
5. **Simple**: Minimal commands, clear output

---

## 📝 License

GNU General Public License v3.0

See [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing

This is a development project. Feel free to:
- Report bugs via GitHub Issues
- Suggest features
- Submit pull requests
- Fork and customize

---

## 🔮 Roadmap

**Current Version: 1.0.0 (Development)**

**Completed:**
- [x] Cross-platform support (Windows and Linux)

Future enhancements (not yet implemented):
- [ ] Category tagging for applications
- [ ] Productivity scoring
- [ ] Weekly/monthly reports
- [ ] Custom time goals
- [ ] Browser tab tracking (optional)
- [ ] macOS support



**Trackly** - Professional Time Tracking for Developers

Made with care for developers who value privacy and simplicity.

*Development Mode Only - Not for Production Deployment*
