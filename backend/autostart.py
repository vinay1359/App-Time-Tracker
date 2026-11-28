"""
Login autostart helpers for Trackly.
"""

from __future__ import annotations

import importlib.util
import os
import platform
import sys
from pathlib import Path
from typing import Dict, List


def get_trackly_cli_argv() -> List[str]:
    """Return an argv prefix that can run the Trackly CLI."""
    spec = importlib.util.find_spec("trackly")
    origin = getattr(spec, "origin", None) if spec else None
    if origin and Path(origin).is_file():
        return [sys.executable, str(Path(origin).resolve())]

    root_script = Path(__file__).resolve().parent.parent / "trackly.py"
    return [sys.executable, str(root_script)]


def autostart_status() -> Dict[str, str | bool]:
    path = _autostart_path()
    return {
        "supported": path is not None,
        "enabled": bool(path and path.exists()),
        "path": str(path) if path else "",
        "platform": platform.system(),
    }


def enable_autostart() -> Dict[str, str | bool]:
    system = platform.system().lower()
    if system == "windows":
        path = _windows_startup_file()
        argv = get_trackly_cli_argv() + ["start"]
        python_exe = argv[0]
        if python_exe.lower().endswith("python.exe"):
            pythonw = python_exe[:-10] + "pythonw.exe"
            if Path(pythonw).exists():
                argv[0] = pythonw
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_windows_cmd_content(argv), encoding="utf-8")
        return autostart_status()

    if system == "linux":
        path = _linux_desktop_file()
        argv = get_trackly_cli_argv() + ["start"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_linux_desktop_content(argv), encoding="utf-8")
        try:
            path.chmod(0o755)
        except OSError:
            pass
        return autostart_status()

    raise RuntimeError(f"Autostart is not supported on {platform.system()}")


def disable_autostart() -> Dict[str, str | bool]:
    path = _autostart_path()
    if not path:
        raise RuntimeError(f"Autostart is not supported on {platform.system()}")
    if path.exists():
        path.unlink()
    return autostart_status()


def _autostart_path() -> Path | None:
    system = platform.system().lower()
    if system == "windows":
        return _windows_startup_file()
    if system == "linux":
        return _linux_desktop_file()
    return None


def _windows_startup_file() -> Path:
    appdata = os.getenv("APPDATA")
    if not appdata:
        raise RuntimeError("APPDATA environment variable is not available")
    return (
        Path(appdata)
        / "Microsoft"
        / "Windows"
        / "Start Menu"
        / "Programs"
        / "Startup"
        / "Trackly.cmd"
    )


def _linux_desktop_file() -> Path:
    config_home = os.getenv("XDG_CONFIG_HOME")
    base = Path(config_home) if config_home else Path.home() / ".config"
    return base / "autostart" / "trackly.desktop"


def _windows_cmd_content(argv: List[str]) -> str:
    quoted = " ".join(_quote_windows_cmd_arg(arg) for arg in argv)
    return f"@echo off\nchcp 65001 >nul\nsetlocal DisableDelayedExpansion\n{quoted} >nul 2>nul\n"


def _linux_desktop_content(argv: List[str]) -> str:
    def quote(arg):
        # Exec quoting is parsed after Desktop Entry string escapes, not by a shell.
        escaped = str(arg).replace("%", "%%")
        for character in ('\\', '"', '`', '$'):
            escaped = escaped.replace(character, "\\" + character)
        escaped = escaped.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")
        return '"' + escaped + '"'

    exec_cmd = " ".join(quote(arg) for arg in argv)
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Trackly\n"
        f"Exec={exec_cmd}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )


def _quote_windows_cmd_arg(arg: str) -> str:
    """Quote a Windows command file argument."""
    return '"' + str(arg).replace('"', "").replace("%", "%%") + '"'
