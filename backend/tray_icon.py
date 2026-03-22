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
    margin = 4
    draw.ellipse([margin, margin, size - margin, size - margin], fill=(34, 139, 230, 255))
    font = ImageFont.load_default()
    for face in ("segoeui.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            font = ImageFont.truetype(face, 28)
            break
        except OSError:
            continue
    text = "T"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(
        ((size - tw) / 2, (size - th) / 2 - 2),
        text,
        fill=(255, 255, 255, 255),
        font=font,
    )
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
    except Exception:
        from PIL import Image as PILImage

        image = PILImage.new("RGBA", (64, 64), (34, 139, 230, 255))

    def tooltip_text() -> str:
        proc = process_mgr.get_process_info()
        uptime = proc.get("uptime_seconds", 0) if proc else 0
        today = storage.load_today()
        total = sum(today.values()) if today else 0
        return f"Trackly — session { _format_uptime(uptime) } | today { _format_uptime(total) }"

    def make_menu(icon):
        import pystray

        def show_today(_i, _item):
            open_terminal_with_trackly("today")

        def show_status(_i, _item):
            open_terminal_with_trackly("status")

        def stop_tracking(_i, _item):
            tracker.stop()
            process_mgr.unregister_process()
            icon.stop()

        return pystray.Menu(
            pystray.MenuItem(
                "Open today's summary (CMD/terminal)",
                show_today,
                default=True,
            ),
            pystray.MenuItem("Open status", show_status),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Stop tracking", stop_tracking),
        )

    icon = pystray.Icon(
        "trackly",
        image,
        tooltip_text(),
        menu=make_menu,
    )
    icon_holder[0] = icon

    def updater():
        while getattr(icon, "visible", True):
            try:
                icon.title = tooltip_text()
                icon.update()
            except Exception:
                pass
            time.sleep(5)

    def setup(icon):
        icon.visible = True
        threading.Thread(target=updater, daemon=True).start()

    try:
        icon.run(setup=setup)
    except Exception:
        _fallback_sleep_loop(tracker)
    finally:
        icon_holder[0] = None


def _fallback_sleep_loop(tracker: "TimeTracker") -> None:
    while tracker.is_running:
        time.sleep(1)
