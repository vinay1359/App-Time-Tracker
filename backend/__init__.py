"""
Backend Package for Trackly
Core tracking engine, storage, and process management
"""

__version__ = "1.0.0"
__all__ = ["TimeTracker", "DataStorage", "ProcessManager"]

from .tracker import TimeTracker
from .storage import DataStorage
from .process_manager import ProcessManager
