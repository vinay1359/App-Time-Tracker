"""
Optional system tray UI for the Trackly daemon.

Uses pystray + Pillow when available. If imports fail (e.g. Linux without GTK),
the daemon runs without a tray icon.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, List

if TYPE_CHECKING:
    from backend.process_manager import ProcessManager
    from backend.storage import DataStorage
    from backend.tracker import TimeTracker


def _format_uptime(seconds: float) -> str:
    total = int(max(0, seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m}m"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"


def _python_exe_for_console() -> str:
    """Use python.exe instead of pythonw so CLI subprocesses get a console on Windows."""
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        alt = exe.replace("pythonw.exe", "python.exe")
        if Path(alt).exists():
            return alt
    return exe


def get_trackly_cli_argv() -> List[str]:
    """Argv prefix to invoke the Trackly CLI (same as `trackly` when on PATH)."""
    w = shutil.which("trackly")
    if w:
        return [w]
    root = Path(__file__).resolve().parent.parent
    return [_python_exe_for_console(), str(root / "trackly.py")]


def open_terminal_with_trackly(subcommand: str) -> None:
    """
    Open a new terminal window running `trackly SUBCOMMAND` (today, status, etc.).
    """
    argv = get_trackly_cli_argv() + [subcommand]
    if sys.platform == "win32":
        creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        subprocess.Popen(
            ["cmd", "/k"] + argv,
            creationflags=creationflags,
            stdin=subprocess.DEVNULL,
            close_fds=False,
        )
        return

    # Linux: try common terminal emulators
    joined = " ".join(shlex.quote(a) for a in argv)
    shell_cmd = f'{joined}; echo ""; read -p "Press Enter to close..."'

    candidates: List[List[str]] = [
        ["gnome-terminal", "--", "bash", "-c", shell_cmd],
        ["konsole", "-e", "bash", "-c", shell_cmd],
        ["xfce4-terminal", "-e", f"bash -c {shlex.quote(shell_cmd)}"],
        ["x-terminal-emulator", "-e", f"bash -c {shlex.quote(shell_cmd)}"],
    ]
    for cmd in candidates:
        if shutil.which(cmd[0]):
            try:
                subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except OSError:
                continue

    # Fallback: run CLI in background (no new window)
    try:
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        pass


def _create_icon_image():
    from PIL import Image, ImageDraw, ImageFont

    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # Draw main clock circle with gradient effect
    margin = 4
    # Outer circle (darker blue border)
    draw.ellipse([margin, margin, size - margin, size - margin],
                 fill=(20, 115, 200, 255), outline=(15, 90, 170, 255), width=2)

    # Inner lighter circle for depth
    inner_margin = margin + 8
    draw.ellipse([inner_margin, inner_margin, size - inner_margin, size - inner_margin],
                 fill=(34, 139, 230, 255))

    # Draw clock hands
    center_x, center_y = size // 2, size // 2

    # Hour hand (short, thick)
    hour_length = 12
    hour_angle = -90  # 12 o'clock position
    import math
    hour_x = center_x + hour_length * math.cos(math.radians(hour_angle))
    hour_y = center_y + hour_length * math.sin(math.radians(hour_angle))
    draw.line([(center_x, center_y), (hour_x, hour_y)], fill=(255, 255, 255, 255), width=3)

    # Minute hand (longer, thinner)
    minute_length = 18
    minute_angle = 30  # 3 o'clock position (pointing to 3)
    minute_x = center_x + minute_length * math.cos(math.radians(minute_angle))
    minute_y = center_y + minute_length * math.sin(math.radians(minute_angle))
    draw.line([(center_x, center_y), (minute_x, minute_y)], fill=(255, 255, 255, 255), width=2)

    # Center dot
    dot_size = 4
    draw.ellipse([center_x - dot_size, center_y - dot_size,
                  center_x + dot_size, center_y + dot_size],
                 fill=(255, 255, 255, 255))

    return image


def run_tray_or_fallback(
    tracker: "TimeTracker",
    process_mgr: "ProcessManager",
    storage: "DataStorage",
    icon_holder: List[Any],
) -> None:
    """
    Run system tray (blocking) or a simple sleep loop if tray is unavailable.
    icon_holder[0] is set to the pystray Icon when created (for signal handler).
    """
    try:
        import pystray
        from PIL import Image
    except ImportError:
        _fallback_sleep_loop(tracker)
        return

    try:
        image = _create_icon_image()
    except Exception as e:
        # Fallback to simple icon if creation fails
        from PIL import Image as PILImage
        image = PILImage.new("RGBA", (64, 64), (34, 139, 230, 255))

    def get_tooltip() -> str:
        """Get dynamic tooltip text"""
        try:
            proc = process_mgr.get_process_info()
            uptime = proc.get("uptime_seconds", 0) if proc else 0
            today = storage.load_today()
            total = sum(today.values()) if today else 0
            return f"Trackly - Session: {_format_uptime(uptime)} | Today: {_format_uptime(total)}"
        except:
            return "Trackly - Time Tracker"

    def show_today(icon, item):
        """Show today's summary in terminal"""
        open_terminal_with_trackly("today")

    def show_status(icon, item):
        """Show status in terminal"""
        open_terminal_with_trackly("status")

    def stop_tracking_handler(icon, item):
        """Stop tracking and exit"""
        try:
            if tracker.is_running:
                tracker.stop()
            process_mgr.unregister_process()
            icon.stop()
        except Exception as e:
            # Force stop anyway
            icon.stop()

    # Create menu
    import pystray
    menu = pystray.Menu(
        pystray.MenuItem(
            "Open Today's Summary",
            show_today,
            default=True
        ),
        pystray.MenuItem(
            "Show Status",
            show_status
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            "Stop Tracking",
            stop_tracking_handler
        )
    )

    icon = pystray.Icon(
        "Trackly",
        image,
        get_tooltip(),
        menu=menu
    )
    icon_holder[0] = icon

    def updater():
        """Update tooltip periodically"""
        while icon.visible:
            try:
                icon.title = get_tooltip()
            except Exception:
                pass
            time.sleep(5)

    def setup_icon(icon_obj):
        """Setup icon on start"""
        icon_obj.visible = True
        threading.Thread(target=updater, daemon=True, name="TrayUpdater").start()

    try:
        icon.run(setup=setup_icon)
    except Exception as e:
        print(f"Tray icon error: {e}")
        _fallback_sleep_loop(tracker)
    finally:
        icon_holder[0] = None


def _fallback_sleep_loop(tracker: "TimeTracker") -> None:
    while tracker.is_running:
        time.sleep(1)
