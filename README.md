# Time

**Professional Time Tracking for Developers**

A clean, private, and professional command-line tool for tracking your application usage on Windows.

---

## Features

- **Clean Design** - Professional CLI interface
- **Local Storage** - All data stays on your machine
- **Zero Telemetry** - No tracking, no analytics
- **Live Dashboard** - Real-time monitoring
- **Smart Commands** - Intelligent typo suggestions
- **Export Support** - JSON and CSV formats
- **Private by Design** - Auto-pauses on incognito/private windows
- **Open Source** - Fully transparent code

---

## Quick Start

### For End Users

**Download and Run (No Python Required)**
1. Download `time.exe` from Releases
2. Run it: `.\time.exe`

**Or Install via pip**
```powershell
pip install time-tracker-cli
time
```

### For Developers

See **[INSTALLATION.md](INSTALLATION.md)** for detailed setup instructions.

---

## Commands

```powershell
time                          # Launch live dashboard
time start                    # Start tracking
time stop                     # Stop tracking
time pause                    # Pause tracking
time resume                   # Resume tracking
time status                   # Show status
time today                    # Today's summary
time history [date]           # View history
time report [--days N]        # Generate reports
time export [--format]        # Export data
time help                     # Show help
time version                  # Show version
```

---

## Examples

**Basic Usage**
```powershell
time                          # Launch dashboard
time start                    # Start tracking
time status                   # Check status
time today                    # View today
```

**Reports & Export**
```powershell
time report --days 7          # Weekly report
time report --days 30         # Monthly report
time export --format json     # Export as JSON
time export --format csv      # Export as CSV
```

**History**
```powershell
time history                  # List all dates
time history 2026-01-10       # Specific date
```

---

## Privacy & Data

- **Local Storage** - All data stays on your machine
- **No Telemetry** - Zero tracking or analytics
- **Private Browsing** - Auto-pause on incognito mode
- **Open Source** - Fully transparent code

**Data Location**: `%LOCALAPPDATA%\Time\daily\`

---

## Keyboard Shortcuts

Global shortcuts (work in background):
- **Ctrl + P** - Pause/Resume
- **Ctrl + Shift + Q** - Stop tracking

---

## Installation

### Developers
See [INSTALLATION.md](INSTALLATION.md) for complete setup guide.

### Users
1. Download `time.exe` from Releases
2. Run it!

---

## Building from Source

```powershell
# Install dependencies
pip install -r requirements.txt

# Install in editable mode
pip install -e .

# Build executable
pip install pyinstaller
pyinstaller time.spec

# Executable will be in: dist\time.exe
```

---

## Project Structure

```
Time/
├── backend/
│   └── tracker.py              # Core tracking engine
├── cli/
│   ├── commands.py             # Command handlers
│   ├── dashboard.py            # Live dashboard
│   ├── views.py                # Display formatting
│   ├── formatters.py           # Output utilities
│   ├── banner.py               # Branding
│   └── command_suggestions.py  # Smart suggestions
├── cli_app.py                  # Main entry point
├── setup.py                    # Package configuration
├── time.spec                   # PyInstaller build config
└── requirements.txt            # Dependencies
```

---

## Smart Features

**Typo Correction**
```
$ time strt
Error: Unknown command 'strt'

Did you mean:
  start          Start time tracking
  stop           Stop time tracking

Run 'time help' to see all available commands
```

---

## License

GNU General Public License v3.0

---

## Support

- Issues: [GitHub Issues](https://github.com/yourusername/Time/issues)
- Discussions: [GitHub Discussions](https://github.com/yourusername/Time/discussions)

---

**Time - Professional Time Tracking for Developers**

Made with care for developers who value privacy and simplicity.
