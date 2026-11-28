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
import os
import importlib.util
from datetime import datetime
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


def _windows_cmd_exe() -> str:
    """Return the real Windows command processor path when available."""
    comspec = os.environ.get("COMSPEC")
    if comspec and Path(comspec).is_file():
        return comspec
    system_cmd = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "cmd.exe"
    if system_cmd.is_file():
        return str(system_cmd)
    return "cmd.exe"


def get_trackly_cli_argv() -> List[str]:
    """Argv prefix to invoke the Trackly CLI (same as `trackly` when on PATH)."""
    # Prefer invoking the actual installed module script via python.exe.
    # This is more reliable than relying on PATH from a detached daemon process.
    spec = importlib.util.find_spec("trackly")
    origin = getattr(spec, "origin", None) if spec else None
    if origin:
        script = Path(origin).resolve()
        if script.is_file():
            return [_python_exe_for_console(), str(script)]

    # Fallback to the console entrypoint if available.
    w = shutil.which("trackly")
    if w:
        return [w]

    # Last fallback: repository-relative trackly.py
    root = Path(__file__).resolve().parent.parent
    return [_python_exe_for_console(), str(root / "trackly.py")]


def open_terminal_with_trackly(subcommand: str) -> None:
    """
    Open a new terminal window running `trackly SUBCOMMAND` (today, status, etc.).
    """
    try:
        argv = get_trackly_cli_argv() + [subcommand]
        _log_tray_global(f"Launch request: subcommand={subcommand}, argv={argv}")
        if sys.platform == "win32":
            creationflags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
            environment = dict(os.environ)
            for index, arg in enumerate(argv):
                environment[f"TRACKLY_LAUNCH_ARG_{index}"] = arg
            joined = " ".join(f'"%TRACKLY_LAUNCH_ARG_{index}%"' for index in range(len(argv)))
            subprocess.Popen(
                f'"{_windows_cmd_exe()}" /d /s /v:off /k "{joined}"',
                env=environment,
                creationflags=creationflags,
                stdin=subprocess.DEVNULL,
                close_fds=False,
            )
            _log_tray_global("Windows launch success via cmd")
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
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _log_tray_global("Non-Windows launch success via direct argv")
    except Exception as e:
        _log_tray_global(f"Launch failure ({subcommand}): {e}")
        print(f"Tray launch error ({subcommand}): {e}")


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


def _tray_log_file(storage: "DataStorage") -> Path:
    return storage.data_dir.parent / "tray.log"


def _log_tray(storage: "DataStorage", message: str) -> None:
    """Write tray diagnostics to a local file (pythonw has no visible stdout)."""
    try:
        p = _tray_log_file(storage)
        with open(p, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} | {message}\n")
    except Exception:
        pass


def _log_tray_global(message: str) -> None:
    """Best-effort tray logging when DataStorage instance is not in scope."""
    candidates: List[Path] = []

    # Normal LocalAppData path.
    local_app_data = os.getenv("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Trackly" / "tray.log")

    # Fallback for environments where LOCALAPPDATA is missing.
    try:
        candidates.append(Path.home() / "AppData" / "Local" / "Trackly" / "tray.log")
    except Exception:
        pass

    # Windows Store Python often redirects to LocalCache\Local.
    try:
        exe_path = Path(sys.executable).resolve()
        parts = [p.lower() for p in exe_path.parts]
        if "packages" in parts:
            idx = parts.index("packages")
            base = Path(*exe_path.parts[:idx + 1])
            candidates.append(base / "LocalCache" / "Local" / "Trackly" / "tray.log")
    except Exception:
        pass

    seen = set()
    for p in candidates:
        key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "a", encoding="utf-8") as f:
                f.write(f"{datetime.now().isoformat()} | {message}\n")
        except Exception:
            continue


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
    except Exception as error:
        _log_tray(storage, f"pystray/Pillow not available; using fallback loop: {error}")
        _fallback_sleep_loop(tracker)
        return

    try:
        image = _create_icon_image()
    except Exception as e:
        _log_tray(storage, f"Icon image creation failed: {e}")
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

    def show_today(*_):
        """Show today's summary in terminal"""
        try:
            _log_tray(storage, "Tray action: open today requested")
            threading.Thread(
                target=open_terminal_with_trackly,
                args=("today",),
                daemon=True,
                name="TrayOpenToday",
            ).start()
        except Exception as e:
            _log_tray(storage, f"Tray action error (today): {e}")
            print(f"Tray action error (today): {e}")

    def show_status(*_):
        """Show status in terminal"""
        try:
            _log_tray(storage, "Tray action: open status requested")
            threading.Thread(
                target=open_terminal_with_trackly,
                args=("status",),
                daemon=True,
                name="TrayOpenStatus",
            ).start()
        except Exception as e:
            _log_tray(storage, f"Tray action error (status): {e}")
            print(f"Tray action error (status): {e}")

    def stop_tracking_handler(icon, *_):
        """Stop tracking and exit"""
        try:
            _log_tray(storage, "Tray action: stop requested")
            if tracker.is_running:
                tracker.stop()
            icon.stop()
        except Exception as e:
            _log_tray(storage, f"Tray stop error: {e}")
            # Force stop anyway
            icon.stop()

    # Create menu
    import pystray
    try:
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
    except Exception as error:
        _log_tray(storage, f"Tray menu unavailable: {error}")
        _fallback_sleep_loop(tracker)
        return

    while tracker.is_running:
        try:
            icon = pystray.Icon(
                "Trackly",
                image,
                get_tooltip(),
                menu=menu
            )
        except Exception as error:
            _log_tray(storage, f"Tray backend unavailable: {error}")
            _fallback_sleep_loop(tracker)
            return
        icon_holder[0] = icon

        def updater(local_icon):
            """Update tooltip periodically"""
            while local_icon.visible and tracker.is_running:
                try:
                    local_icon.title = get_tooltip()
                except Exception as e:
                    _log_tray(storage, f"Tray tooltip update error: {e}")
                time.sleep(5)

        def setup_icon(icon_obj):
            """Setup icon on start"""
            if not tracker.is_running:
                icon_obj.stop()
                return
            icon_obj.visible = True
            _log_tray(storage, "Tray icon started")
            threading.Thread(target=updater, args=(icon_obj,), daemon=True, name="TrayUpdater").start()

        try:
            icon.run(setup=setup_icon)
            _log_tray(storage, "Tray icon loop exited")
        except Exception as e:
            _log_tray(storage, f"Tray icon error: {e}")
        finally:
            icon_holder[0] = None

        # If tracking is still running but tray loop ended, restart tray.
        if tracker.is_running:
            _log_tray(storage, "Tray icon exited unexpectedly; restarting in 2s")
            time.sleep(2)


def _fallback_sleep_loop(tracker: "TimeTracker") -> None:
    while tracker.is_running:
        time.sleep(1)
