"""
Platform Utilities for Trackly

Provides cross-platform support for Windows and Linux.
Handles platform-specific window tracking and system operations.
"""

import sys
import platform
from typing import Optional, Tuple


def get_platform() -> str:
    """
    Get the current platform
    
    Returns:
        'windows', 'linux', or 'darwin' (macOS)
    """
    system = platform.system().lower()
    if system == 'windows':
        return 'windows'
    elif system == 'linux':
        return 'linux'
    elif system == 'darwin':
        return 'darwin'
    else:
        return 'unknown'


def is_windows() -> bool:
    """Check if running on Windows"""
    return get_platform() == 'windows'


def is_linux() -> bool:
    """Check if running on Linux"""
    return get_platform() == 'linux'


def is_macos() -> bool:
    """Check if running on macOS"""
    return get_platform() == 'darwin'


def get_active_window_info() -> Optional[Tuple[str, str]]:
    """
    Get information about the currently active window
    
    Returns:
        Tuple of (app_name, window_title) or None if failed
    """
    platform_name = get_platform()
    
    if platform_name == 'windows':
        return _get_active_window_windows()
    elif platform_name == 'linux':
        return _get_active_window_linux()
    else:
        return None


def _get_active_window_windows() -> Optional[Tuple[str, str]]:
    """Get active window on Windows using win32 API"""
    try:
        import win32gui
        import win32process
        import psutil

        # Get active window
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None

        # Get window title
        window_title = win32gui.GetWindowText(hwnd)

        # Get process ID
        _, pid = win32process.GetWindowThreadProcessId(hwnd)

        # Get process name
        try:
            process = psutil.Process(pid)
            app_name = process.name()

            # Clean up app name (remove .exe)
            if app_name.endswith('.exe'):
                app_name = app_name[:-4]

            # Map common Windows app names to friendly names
            app_name_map = {
                'msedge': 'Microsoft Edge',
                'chrome': 'Google Chrome',
                'firefox': 'Mozilla Firefox',
                'brave': 'Brave Browser',
                'code': 'Visual Studio Code',
                'devenv': 'Visual Studio',
                'windowsterminal': 'Windows Terminal',
                'cmd': 'Command Prompt',
                'powershell': 'PowerShell',
                'explorer': 'File Explorer',
                'notepad': 'Notepad',
                'notepad++': 'Notepad++',
                'winword': 'Microsoft Word',
                'excel': 'Microsoft Excel',
                'powerpnt': 'Microsoft PowerPoint',
                'outlook': 'Microsoft Outlook',
                'teams': 'Microsoft Teams',
                'slack': 'Slack',
                'discord': 'Discord',
                'spotify': 'Spotify',
                'steam': 'Steam',
                'pycharm64': 'PyCharm',
                'idea64': 'IntelliJ IDEA',
                'webstorm64': 'WebStorm',
                'sublime_text': 'Sublime Text',
                'atom': 'Atom',
                'gimp': 'GIMP',
                'photoshop': 'Adobe Photoshop',
                'illustrator': 'Adobe Illustrator',
                'vlc': 'VLC Media Player',
                'zoom': 'Zoom',
                'skype': 'Skype',
            }

            # Convert to lowercase for lookup
            app_name_lower = app_name.lower()

            # Use friendly name if available, otherwise capitalize
            if app_name_lower in app_name_map:
                app_name = app_name_map[app_name_lower]
            else:
                # Capitalize first letter for unknown apps
                app_name = app_name.capitalize()

            return (app_name, window_title)

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None

    except Exception as e:
        return None


def _get_active_window_linux() -> Optional[Tuple[str, str]]:
    """Get active window on Linux using X11 or Wayland"""
    
    # Try X11 first (most common)
    result = _get_active_window_x11()
    if result:
        return result
    
    # Try Wayland if X11 fails
    result = _get_active_window_wayland()
    if result:
        return result
    
    return None


def _get_active_window_x11() -> Optional[Tuple[str, str]]:
    """Get active window using X11 (xdotool/xprop)"""
    try:
        import subprocess
        import psutil
        
        # Get active window ID using xdotool
        try:
            window_id = subprocess.check_output(
                ['xdotool', 'getactivewindow'],
                stderr=subprocess.DEVNULL
            ).decode('utf-8').strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            return None
        
        if not window_id:
            return None
        
        # Get window title
        try:
            window_title = subprocess.check_output(
                ['xdotool', 'getwindowname', window_id],
                stderr=subprocess.DEVNULL
            ).decode('utf-8').strip()
        except subprocess.CalledProcessError:
            window_title = ""
        
        # Get PID using xprop
        try:
            xprop_output = subprocess.check_output(
                ['xprop', '-id', window_id, '_NET_WM_PID'],
                stderr=subprocess.DEVNULL
            ).decode('utf-8').strip()
            
            # Parse PID from output like "_NET_WM_PID(CARDINAL) = 12345"
            pid = int(xprop_output.split('=')[-1].strip())
            
            # Get process name
            process = psutil.Process(pid)
            app_name = process.name()
            
            # Capitalize first letter for consistency
            app_name = app_name.capitalize()
            
            return (app_name, window_title)
            
        except (subprocess.CalledProcessError, ValueError, psutil.NoSuchProcess):
            return None
    
    except Exception as e:
        return None


def _get_active_window_wayland() -> Optional[Tuple[str, str]]:
    """
    Get active window on Wayland
    
    Note: Wayland has security restrictions that make window tracking difficult.
    This is a best-effort implementation that may have limitations.
    """
    try:
        import subprocess
        import psutil
        
        # Try using swaymsg for Sway compositor
        try:
            output = subprocess.check_output(
                ['swaymsg', '-t', 'get_tree'],
                stderr=subprocess.DEVNULL
            ).decode('utf-8')
            
            import json
            tree = json.loads(output)
            
            # Find focused window
            def find_focused(node):
                if node.get('focused'):
                    return node
                for child in node.get('nodes', []) + node.get('floating_nodes', []):
                    result = find_focused(child)
                    if result:
                        return result
                return None
            
            focused = find_focused(tree)
            if focused:
                app_name = focused.get('app_id', '') or focused.get('window_properties', {}).get('class', 'Unknown')
                window_title = focused.get('name', '')
                
                # Capitalize for consistency
                app_name = app_name.capitalize()
                
                return (app_name, window_title)
        
        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError):
            pass
        
        # Try using hyprctl for Hyprland compositor
        try:
            output = subprocess.check_output(
                ['hyprctl', 'activewindow', '-j'],
                stderr=subprocess.DEVNULL
            ).decode('utf-8')
            
            import json
            window = json.loads(output)
            
            app_name = window.get('class', 'Unknown')
            window_title = window.get('title', '')
            
            app_name = app_name.capitalize()
            
            return (app_name, window_title)
        
        except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError):
            pass
        
        return None
    
    except Exception as e:
        return None


def get_data_directory() -> str:
    """
    Get platform-specific data directory
    
    Returns:
        Path to data directory
    """
    import os
    from pathlib import Path
    
    platform_name = get_platform()
    
    if platform_name == 'windows':
        # Windows: %LOCALAPPDATA%\Trackly\data
        local_app_data = os.getenv('LOCALAPPDATA')
        if not local_app_data:
            raise RuntimeError("LOCALAPPDATA environment variable not found")
        return str(Path(local_app_data) / "Trackly" / "data")
    
    elif platform_name == 'linux':
        # Linux: ~/.local/share/trackly/data
        home = os.path.expanduser("~")
        return str(Path(home) / ".local" / "share" / "trackly" / "data")
    
    elif platform_name == 'darwin':
        # macOS: ~/Library/Application Support/Trackly/data
        home = os.path.expanduser("~")
        return str(Path(home) / "Library" / "Application Support" / "Trackly" / "data")
    
    else:
        # Fallback to home directory
        home = os.path.expanduser("~")
        return str(Path(home) / ".trackly" / "data")


def check_platform_dependencies() -> Tuple[bool, str]:
    """
    Check if platform-specific dependencies are available
    
    Returns:
        Tuple of (success, message)
    """
    platform_name = get_platform()
    
    if platform_name == 'windows':
        try:
            import win32gui
            import win32process
            import psutil
            return (True, "All Windows dependencies available")
        except ImportError as e:
            return (False, f"Missing Windows dependency: {e.name}\nInstall: pip install pywin32 psutil")
    
    elif platform_name == 'linux':
        import subprocess
        
        # Check for psutil
        try:
            import psutil
        except ImportError:
            return (False, "Missing dependency: psutil\nInstall: pip install psutil")
        
        # Check for xdotool (X11)
        try:
            subprocess.run(['xdotool', '--version'], 
                         stdout=subprocess.DEVNULL, 
                         stderr=subprocess.DEVNULL,
                         check=True)
            has_xdotool = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            has_xdotool = False
        
        # Check for xprop (X11)
        try:
            subprocess.run(['xprop', '-version'], 
                         stdout=subprocess.DEVNULL, 
                         stderr=subprocess.DEVNULL,
                         check=True)
            has_xprop = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            has_xprop = False
        
        if has_xdotool and has_xprop:
            return (True, "All Linux dependencies available (X11)")
        else:
            missing = []
            if not has_xdotool:
                missing.append("xdotool")
            if not has_xprop:
                missing.append("xprop")
            
            return (False, 
                   f"Missing Linux dependencies: {', '.join(missing)}\n"
                   f"Install: sudo apt install {' '.join(missing)} (Debian/Ubuntu)\n"
                   f"     or: sudo dnf install {' '.join(missing)} (Fedora)\n"
                   f"     or: sudo pacman -S {' '.join(missing)} (Arch)")
    
    else:
        return (False, f"Platform '{platform_name}' is not yet supported")
