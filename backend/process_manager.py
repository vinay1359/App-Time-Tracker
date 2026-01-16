"""
Process Manager for Trackly

Manages background process lifecycle and state persistence.
Ensures tracker can run independently of CLI window.
"""

import os
import sys
import json
import psutil
import signal
import atexit
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict


class ProcessManager:
    """
    Manages background process state and lifecycle
    
    Stores PID and state information to enable:
    - Detection of running tracker
    - Graceful shutdown
    - Process cleanup
    """
    
    def __init__(self):
        """Initialize process manager"""
        # State file location
        local_app_data = os.getenv('LOCALAPPDATA')
        if not local_app_data:
            raise RuntimeError("LOCALAPPDATA environment variable not found")
        
        self.state_dir = Path(local_app_data) / "Trackly"
        self.state_dir.mkdir(parents=True, exist_ok=True)
        
        self.state_file = self.state_dir / "process_state.json"
        self.pid_file = self.state_dir / "trackly.pid"
        
        # Register cleanup on exit
        atexit.register(self.cleanup)
    
    def is_running(self) -> bool:
        """
        Check if tracker is currently running
        
        Returns:
            True if a tracker process is active
        """
        if not self.pid_file.exists():
            return False
        
        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            # Check if process exists and is trackly
            if psutil.pid_exists(pid):
                try:
                    proc = psutil.Process(pid)
                    # Verify it's a Python process running trackly
                    cmdline = ' '.join(proc.cmdline())
                    if 'trackly' in cmdline.lower() or 'python' in proc.name().lower():
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # PID file exists but process doesn't - clean up
            self.pid_file.unlink()
            return False
        
        except Exception:
            return False
    
    def get_running_pid(self) -> Optional[int]:
        """Get PID of running tracker process"""
        if not self.is_running():
            return None
        
        try:
            with open(self.pid_file, 'r') as f:
                return int(f.read().strip())
        except Exception:
            return None
    
    def register_process(self) -> bool:
        """
        Register current process as the tracker
        
        Returns:
            True if registered successfully
        """
        try:
            # Check if already running
            if self.is_running():
                return False
            
            # Write PID file
            with open(self.pid_file, 'w') as f:
                f.write(str(os.getpid()))
            
            # Write state file
            state = {
                "pid": os.getpid(),
                "started_at": datetime.now().isoformat(),
                "python_version": sys.version,
                "command": ' '.join(sys.argv)
            }
            
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
            
            return True
        
        except Exception as e:
            print(f"Error registering process: {e}")
            return False
    
    def unregister_process(self) -> bool:
        """
        Unregister current process
        
        Returns:
            True if unregistered successfully
        """
        try:
            # Remove PID file
            if self.pid_file.exists():
                self.pid_file.unlink()
            
            # Update state file
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                
                state["stopped_at"] = datetime.now().isoformat()
                state["status"] = "stopped"
                
                with open(self.state_file, 'w') as f:
                    json.dump(state, f, indent=2)
            
            return True
        
        except Exception as e:
            print(f"Error unregistering process: {e}")
            return False
    
    def stop_running_process(self) -> bool:
        """
        Stop the currently running tracker process
        
        Returns:
            True if stopped successfully
        """
        pid = self.get_running_pid()
        if not pid:
            return False
        
        try:
            # Try graceful shutdown first
            proc = psutil.Process(pid)
            proc.terminate()
            
            # Wait for process to end
            try:
                proc.wait(timeout=5)
            except psutil.TimeoutExpired:
                # Force kill if it doesn't stop
                proc.kill()
            
            # Clean up files
            self.unregister_process()
            
            return True
        
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            # Process already gone or can't access
            self.unregister_process()
            return True
        
        except Exception as e:
            print(f"Error stopping process: {e}")
            return False
    
    def get_process_info(self) -> Optional[Dict]:
        """
        Get information about running tracker process
        
        Returns:
            Dictionary with process info, or None if not running
        """
        if not self.is_running():
            return None
        
        try:
            pid = self.get_running_pid()
            if not pid:
                return None
            
            proc = psutil.Process(pid)
            
            # Load state file
            state = {}
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
            
            # Calculate uptime
            started_at = state.get("started_at")
            uptime_seconds = 0
            if started_at:
                start_time = datetime.fromisoformat(started_at)
                uptime_seconds = (datetime.now() - start_time).total_seconds()
            
            return {
                "pid": pid,
                "status": proc.status(),
                "cpu_percent": proc.cpu_percent(interval=0.1),
                "memory_mb": proc.memory_info().rss / (1024 * 1024),
                "started_at": started_at,
                "uptime_seconds": uptime_seconds,
                "command": state.get("command", "")
            }
        
        except Exception as e:
            print(f"Error getting process info: {e}")
            return None
    
    def cleanup(self):
        """Cleanup function called on exit"""
        try:
            # Only clean up if this is the registered process
            current_pid = os.getpid()
            registered_pid = self.get_running_pid()
            
            if registered_pid == current_pid:
                self.unregister_process()
        except Exception:
            pass
    
    def setup_signal_handlers(self, stop_callback):
        """
        Setup signal handlers for graceful shutdown
        
        Args:
            stop_callback: Function to call when shutdown signal received
        """
        def signal_handler(signum, frame):
            print("\nReceived shutdown signal, stopping tracker...")
            stop_callback()
            sys.exit(0)
        
        # Register handlers for common shutdown signals
        try:
            signal.signal(signal.SIGINT, signal_handler)   # Ctrl+C
            signal.signal(signal.SIGTERM, signal_handler)  # Termination
            
            # Windows-specific
            if hasattr(signal, 'SIGBREAK'):
                signal.signal(signal.SIGBREAK, signal_handler)  # Ctrl+Break
        
        except Exception as e:
            print(f"Warning: Could not setup all signal handlers: {e}")
