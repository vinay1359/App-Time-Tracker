# Trackly - Linux Installation Guide

**Private app time tracking for Linux**

Trackly supports X11 and has active-window backends for Sway and Hyprland on Wayland.
GNOME and KDE Wayland sessions are not supported by the current collector.

---

## System Requirements

- **Operating System**: Linux (any modern distribution)
- **Python**: 3.11 or higher
- **Display Server**: X11 (recommended) or Wayland
- **Desktop Environment**: X11 desktops, or Sway/Hyprland on Wayland

---

## Prerequisites

### 1. Check Python Version

```bash
python3 --version
```

You should see Python 3.11 or higher. If not, install a supported Python version.

The default `python3` on older distributions can still be too old. Verify the
version after installation and use a Python 3.11+ interpreter to create the venv.

```bash
# Debian/Ubuntu
sudo apt update
sudo apt install python3 python3-pip python3-venv

# Fedora
sudo dnf install python3 python3-pip

# Arch Linux
sudo pacman -S python python-pip
```

### 2. Install System Dependencies

Trackly needs system tools to track active windows. The requirements differ based on your display server. Idle detection on X11 uses `xprintidle` when available.

#### For X11 (Most Common)

```bash
# Debian/Ubuntu
sudo apt install xdotool x11-utils xprintidle

# Fedora
sudo dnf install xdotool xorg-x11-utils xprintidle

# Arch Linux
sudo pacman -S xdotool xorg-xprop xprintidle
```

#### System tray icon (optional)

The daemon uses **pystray** for the notification-area icon. On many distributions you need GTK / AppIndicator libraries (names vary by distro):

```bash
# Debian/Ubuntu (examples; install one set that matches your desktop)
sudo apt install gir1.2-appindicator3-0.1 gir1.2-gtk-3.0
# or
sudo apt install libappindicator3-1
```

If the tray cannot start, **tracking still runs** in the background; use `trackly status` and `trackly today` from a terminal.

#### For Wayland

**Sway Compositor:**
```bash
# Sway usually includes swaymsg by default
# If not:
sudo apt install sway  # Debian/Ubuntu
sudo dnf install sway  # Fedora
sudo pacman -S sway    # Arch
```

**Hyprland Compositor:**
```bash
# Hyprland includes hyprctl by default
```

**GNOME/KDE on Wayland:**
The current collector does not support these sessions. Use an X11 session instead.

Idle detection uses `xprintidle` and is not generally available for native Wayland
applications, even when active-window tracking works through Sway or Hyprland.

### 3. Verify Installation

Check if the required tools are installed:

```bash
# For X11
which xdotool
which xprop

# For Wayland (Sway)
which swaymsg

# For Wayland (Hyprland)
which hyprctl
```

---

## Installation

### Step 1: Clone or Download the Repository

```bash
# Clone from GitHub
git clone https://github.com/vinay1359/App-Time-Tracker.git
cd App-Time-Tracker

# Or if you downloaded a zip file
unzip App-Time-Tracker-main.zip
cd App-Time-Tracker-main
```

### Step 2: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate
```

**Note**: You'll need to activate the virtual environment every time you open a new terminal:
```bash
source venv/bin/activate
```

### Step 3: Install Python Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

### Step 4: Install Trackly

```bash
# Install in development mode
pip install -e .
```

### Step 5: Verify Installation

```bash
trackly --version
```

You should see the Trackly version information.

---

## Usage

### Basic Commands

```bash
# Start tracking
trackly start

# Check status
trackly status

# View today's summary
trackly today

# Stop tracking
trackly stop

# View help
trackly help
```

### Complete Workflow Example

```bash
# 1. Start tracking
trackly start
# Output: OK Tracking started in background

# 2. Work on your tasks...
# Trackly runs silently in the background

# 3. Check what's being tracked
trackly status
# Output: TRACKING ACTIVE (running for 1h 23m)
#         Today's total and app count

# 4. View today's summary
trackly today
# Shows breakdown by application

# 5. Stop tracking when done
trackly stop
# Output: OK Tracking stopped
#         Today's Usage: 3h 45m
```

---

## Data Storage

### Location

Your tracking data is stored locally at:
```
~/.local/share/trackly/data/
```

Settings live at `~/.local/share/trackly/config.json`. Privacy and idle changes
take effect after restarting tracking. Reports read the latest saved checkpoints.
Stop tracking before importing, correcting, deleting, or restoring history.

### View Your Data

```bash
# List all tracked dates
trackly history

# View specific date
trackly history 2026-01-18

# View summary by application
trackly summary

# Export all data to JSON
trackly export
```

### Manual Access

```bash
# Navigate to data directory
cd ~/.local/share/trackly/data/

# List all tracking files
ls -lh

# View today's data
cat $(date +%Y-%m-%d).json | python3 -m json.tool
```

---

## Troubleshooting

### Issue: "Command not found: trackly"

**Solution 1**: Ensure virtual environment is activated
```bash
source venv/bin/activate
trackly --version
```

**Solution 2**: Add to PATH
```bash
# Find the installation path
which trackly

# If not found, reinstall
pip install -e .
```

### Issue: "Missing Linux dependencies"

**Solution**: Install system packages
```bash
# For X11
sudo apt install xdotool x11-utils  # Debian/Ubuntu
sudo dnf install xdotool xorg-x11-utils  # Fedora
sudo pacman -S xdotool xorg-xprop  # Arch

# Check if installed
xdotool version
xprop -version
```

### Issue: "Tracking not working on Wayland"

**Solution**: Wayland has security restrictions. Try these options:

1. **Switch to X11** for the supported active-window backend
   ```bash
   # Log out and select "X11" or "Xorg" session at login screen
   ```

2. **Use Sway/Hyprland** (better Wayland support)
   - Trackly has better support for Sway and Hyprland compositors

3. **Check compositor support**
   ```bash
   # For Sway
   swaymsg -t get_tree
   
   # For Hyprland
   hyprctl activewindow
   ```

### Issue: "Permission denied" errors

**Solution**: Ensure proper permissions
```bash
# Check data directory permissions
ls -la ~/.local/share/trackly/

# Fix if needed
chmod -R u+rw ~/.local/share/trackly/
```

### Issue: "Tracker won't stop"

**Solution 1**: Use the stop command
```bash
trackly stop
```

**Solution 2**: Inspect the exact daemon if stopping fails
```bash
# Inspect the PID and command line before taking action
ps aux | grep trackly
```

`trackly stop` requests cooperative shutdown and waits up to five seconds.
If it fails, check `trackly status` and storage permissions before retrying.
Do not use broad `pkill` patterns. If you must send a signal manually, target only
the verified daemon PID. `kill -9` bypasses the final save and can lose pending time.

### Issue: "High CPU usage"

**Solution**: Restart the tracker
```bash
trackly stop
trackly start
```

If the issue persists, check for conflicts:
```bash
ps aux | grep python
```

---

## Privacy & Security

### What Trackly Tracks
- Tracks application names (e.g., "Firefox", "VSCode")
- Tracks time spent in each application
- Stores the latest daemon start/stop times in process state, not a session timeline
- Stores window titles only in opt-in `browser-tabs` or `titles` mode

### What Trackly Does NOT Track
- Does not track keystrokes or mouse movements
- Does not capture screen content or screenshots
- Does not store window titles unless explicitly configured
- Does not track network activity
- Does not track file access
- Does not send data to external servers

### Data Privacy
- **100% Local**: All data stays on your machine
- **No Telemetry**: Zero external connections
- **Open Source**: Inspect the code yourself
- **Your Control**: Delete data anytime

Records are not encrypted. Stop tracking before deleting history with `trackly clear`.
Changing privacy mode does not erase titles already stored. See the README's
[tracking limits and recovery](README.md#tracking-limits-and-recovery) for save,
idle-detection, and CSV-import limits.

---

## Advanced Usage

### Running on Startup

To automatically start tracking when you log in:

Use desktop autostart unless you already manage graphical user services. The
systemd example requires the service to receive your desktop's `DISPLAY` and,
where applicable, `XAUTHORITY`, `WAYLAND_DISPLAY`, and compositor socket variables.
Without the correct session environment, the daemon can run without collecting windows.

**Method 1: Systemd User Service**

Create a service file:
```bash
mkdir -p ~/.config/systemd/user/
nano ~/.config/systemd/user/trackly.service
```

Add this content:
```ini
[Unit]
Description=Trackly Time Tracker
After=graphical-session.target

[Service]
Type=simple
ExecStart=/path/to/your/venv/bin/python /path/to/App-Time-Tracker/trackly_daemon.py
ExecStop=/path/to/your/venv/bin/trackly stop
Restart=on-failure

[Install]
WantedBy=default.target
```

Enable and start:
```bash
systemctl --user daemon-reload
systemctl --user enable trackly.service
systemctl --user start trackly.service
```

**Method 2: Desktop Autostart**

Use the built-in command to generate an entry with escaped installation paths:
```bash
trackly autostart on
trackly autostart
```

Disable it with:
```bash
trackly autostart off
```

Choose one startup method. The systemd example runs the daemon in the foreground
because `trackly start` detaches and is not a `Type=simple` service process.

### Viewing status and logs

```bash
# Check if tracking is running
trackly status

# View process information
ps aux | grep trackly

# Monitor in real-time
watch -n 2 trackly status

# Tray diagnostics, when present
tail -n 50 ~/.local/share/trackly/tray.log

# For a systemd user service
journalctl --user -u trackly.service
```

---

## X11 vs Wayland

### X11 (Recommended)
- Full window tracking support
- Works with all desktop environments
- Requires usable `xdotool` and `xprop` access to the active X11 session

### Wayland
- Limited support due to security restrictions
- Works with Sway compositor
- Works with Hyprland compositor
- GNOME/KDE native Wayland windows are not supported by the current collector
- Idle-time reporting is limited

Native Linux GUI and login startup were not exercised during the latest
Windows-based repair verification. These are collector capabilities, not a claim
that every distribution and desktop combination has been tested.

**How to check your display server:**
```bash
echo $XDG_SESSION_TYPE
# Output: x11 or wayland
```

---

## Reporting Issues

If you encounter problems:

1. **Check this guide** for solutions
2. **Verify dependencies** are installed
3. **Test basic functionality**:
   ```bash
   trackly --version
   trackly start
   trackly status
   trackly stop
   ```
4. **Collect information**:
   ```bash
   # System info
   uname -a
   python3 --version
   echo $XDG_SESSION_TYPE
   
   # Trackly info
   trackly --version
   pip list | grep -E "(psutil|rich)"
   ```
5. **Report on GitHub** with the collected information

---

## Additional Resources

### Configuration Files
- Data: `~/.local/share/trackly/data/`
- Settings: `~/.local/share/trackly/config.json`
- Latest daemon state: `~/.local/share/trackly/process_state.json`
- Ownership lock: `~/.local/share/trackly/tracker.lock` (do not delete while running)
- Desktop autostart: `${XDG_CONFIG_HOME:-$HOME/.config}/autostart/trackly.desktop`

### Useful Commands
```bash
# Check disk usage
du -sh ~/.local/share/trackly/

# Backup your data
trackly stop
tar -czf trackly-backup-$(date +%Y%m%d).tar.gz -C "$HOME/.local/share" trackly

# Extract a trusted backup for inspection before restoring
mkdir -p trackly-restore
tar -xzf trackly-backup-20260118.tar.gz -C trackly-restore
```

While tracking is stopped, review the extracted `trackly/data` and `trackly/config.json`
before copying them back. Keep a backup of current files first. Do not restore PID,
stop-request, lock, or process-state files from another run.

### Uninstallation

If you created the systemd service, disable it with
`systemctl --user disable --now trackly.service` before uninstalling. The built-in
`autostart off` command removes only the desktop entry, not a custom service.

```bash
# Stop tracking
trackly stop

# Remove the built-in login entry before uninstalling
trackly autostart off
pip uninstall trackly-cli

# Optional permanent deletion: back up first
rm -rf ~/.local/share/trackly/

# Remove only this project's virtual environment, from the project directory
deactivate
rm -rf venv/
```

---

## Tips for Linux Users

1. **Close the terminal when you want**. Tracking runs as a detached daemon.
2. **Use `trackly help COMMAND`** when you need a reminder
3. **Monitor with systemd** for automatic restarts
4. **Backup regularly** using cron jobs
5. **Check logs** if something seems off

---

## Quick Reference

```bash
# Installation
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .

# Daily Usage
trackly start    # Start tracking
trackly status   # Check status
trackly today    # View today
trackly week     # View this week
trackly month    # View this month
trackly stop     # Stop tracking

# Goals and categories
trackly categories
trackly goals set coding 4h
trackly streak

# Data Management
trackly report --last 7d  # Flexible report
trackly history           # List dates
trackly summary           # App summary
trackly export --csv      # CSV export
trackly autostart on      # Start on login
trackly clear             # Clear all data

# Troubleshooting
ps aux | grep trackly  # Find process
trackly stop          # Stop cooperatively
trackly --version      # Check version
```

---

**Trackly** - Private app time tracking for Windows and Linux

Made with care for Linux developers who value privacy and simplicity.

*For Windows users, see the main README.md*
