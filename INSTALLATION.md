# Installation Guide

Complete installation instructions for developers and end users.

---

## For Developers (Development Mode)

### Initial Setup

**1. Clone the Repository**
```powershell
git clone https://github.com/yourusername/Time.git
cd Time
```

**2. Create Virtual Environment**
```powershell
# Create venv
python -m venv venv

# Activate it
.\venv\Scripts\activate

# You should see (venv) in your prompt
```

**3. Install Dependencies**
```powershell
# Install in editable mode (recommended for development)
pip install -e .

# This installs all dependencies and creates the 'time' command
```

**4. Verify Installation**
```powershell
time version

# Output should be:
# Time v1.0.0
# Professional Time Tracking for Developers
```

---

### Daily Development Workflow

**Activate Environment**
```powershell
# Navigate to project
cd C:\Users\vinay\Documents\App-Time-Tracker

# Activate venv
.\venv\Scripts\activate
```

**Run Commands**
```powershell
# Use the 'time' command (works anywhere when venv is active)
time help
time start
time today

# OR run directly without installing
python cli_app.py help
python cli_app.py start
```

**Make Changes**
1. Edit files in `cli/` or `backend/`
2. Changes are immediately available (thanks to `pip install -e .`)
3. Test with: `time [command]` or `python cli_app.py [command]`

---

### Building the Executable

**When ready to create distributable exe:**

```powershell
# 1. Make sure venv is active
.\venv\Scripts\activate

# 2. Install PyInstaller (if not already)
pip install pyinstaller

# 3. Build the executable
pyinstaller time.spec

# 4. Find your exe
# Location: .\dist\time.exe

# 5. Test it
.\dist\time.exe version
.\dist\time.exe help
```

**The `time.exe` in `dist\` folder is what you distribute to users!**

---

## For End Users (Published/Production Mode)

### Option 1: Standalone Executable (No Python Needed)

**Easiest method - no setup required!**

1. Download `time.exe` from [Releases](https://github.com/yourusername/Time/releases)
2. Put it anywhere you want
3. Run it:
   ```powershell
   .\time.exe
   ```
4. Done!

**Optional:** Add to PATH for system-wide access:
```powershell
# Add the folder containing time.exe to your PATH
# Then you can run just: time
```

### Option 2: Install via pip (Python 3.8+)

**If you have Python installed:**

```powershell
# Install the package
pip install time-tracker-cli

# Run from anywhere
time
time help
time start
```

---

## Troubleshooting

### "time" command not found (Development Mode)

**Cause:** Virtual environment not activated OR not installed

**Solution:**
```powershell
# Activate venv
.\venv\Scripts\activate

# Reinstall
pip install -e .

# Verify
time version
```

### "time" command not working in regular CMD (outside venv)

**This is expected!** In development mode, the `time` command only works inside the virtual environment.

**Options:**
1. Always activate venv first: `.\venv\Scripts\activate`
2. Use directly: `python cli_app.py [command]`
3. Build exe and use that: `.\dist\time.exe`

### Permission Errors

```powershell
# Run PowerShell as Administrator
```

### Import Errors

```powershell
# Reinstall dependencies
pip install -r requirements.txt
pip install -e .
```

### Data Not Saving

```powershell
# Check directory permissions
echo %LOCALAPPDATA%\Time
```

---

## Development vs Production

### Development Mode (You are here)
- Use: `python cli_app.py` or `time` (in venv)
- Changes take effect immediately
- Debugging is easy
- Requires Python and venv

### Production Mode (For end users)
- Use: `time.exe` (no Python needed)
- Standalone executable
- No dependencies required
- Build with: `pyinstaller time.spec`

---

## Quick Command Reference

### Development Commands
```powershell
# Activate environment
.\venv\Scripts\activate

# Run app
python cli_app.py [command]
# OR
time [command]

# Install/Reinstall
pip install -e .

# Build executable
pyinstaller time.spec
```

### Testing
```powershell
# Test version
time version

# Test help
time help

# Test wrong command (smart suggestions)
time strt

# Test actual commands
time start
time status
```

---

## What Each File Does

- **cli_app.py** - Main entry point, command routing
- **setup.py** - Package configuration, defines 'time' command
- **time.spec** - PyInstaller configuration for building exe
- **requirements.txt** - Python dependencies
- **cli/** - All CLI interface code
- **backend/** - Core tracking logic
- **venv/** - Virtual environment (not in git)

---

## Next Steps

### For Development:
1. Activate venv: `.\venv\Scripts\activate`
2. Make changes to code
3. Test: `time [command]`
4. Commit changes

### For Distribution:
1. Update version in `setup.py` and `cli/banner.py`
2. Build exe: `pyinstaller time.spec`
3. Test exe: `.\dist\time.exe`
4. Create GitHub release
5. Attach `time.exe` to release

---

## Important Notes

- **Virtual Environment**: Always activate before development
- **Editable Install**: `pip install -e .` means changes apply immediately
- **Command Name**: The command is `time` (not timetracker or samay)
- **Data Location**: `%LOCALAPPDATA%\Time\daily\`
- **No Old Names**: All references to old names removed

---

**Need help?** Open an issue on GitHub!
