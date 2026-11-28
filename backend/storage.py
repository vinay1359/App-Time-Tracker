"""
Data Storage Layer for Trackly

Handles all data persistence, loading, and management.
Stores data locally in JSON format.
"""

import csv
import json
import math
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict


class DataStorage:
    """
    Manages local data storage for time tracking
    
    Data storage locations:
    - Windows: %LOCALAPPDATA%/Trackly/data/
    - Linux: ~/.local/share/trackly/data/
    - macOS: ~/Library/Application Support/Trackly/data/
    
    Format: One JSON file per day (YYYY-MM-DD.json)
    """

    MAX_DATA_FILE_BYTES = 10 * 1024 * 1024
    MAX_APP_NAME_LENGTH = 200
    MAX_APP_SECONDS_PER_DAY = 24 * 60 * 60
    
    def __init__(self, custom_path: Optional[str] = None):
        """
        Initialize storage
        
        Args:
            custom_path: Optional custom storage path (for testing)
        """
        if custom_path:
            self.data_dir = Path(custom_path)
        else:
            # Use platform-specific data directory
            from backend.platform_utils import get_data_directory
            self.data_dir = Path(get_data_directory())
        
        # Create directory if it doesn't exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Metadata file for tracking sessions
        self.metadata_file = self.data_dir.parent / "metadata.json"
    
    def save_today(self, data: Dict[str, float]) -> bool:
        """
        Save today's tracking data
        
        Args:
            data: Dictionary mapping app names to seconds spent
        
        Returns:
            True if saved successfully
        """
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            file_path = self.data_dir / f"{today}.json"
            save_data = self._build_day_payload(today, data)
            
            # Write to file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, indent=2, ensure_ascii=False, allow_nan=False)
            
            return True
        
        except Exception as e:
            print(f"Error saving data: {e}")
            return False

    def save_date(self, date: str, data: Dict[str, float]) -> bool:
        """
        Save tracking data for a specific date.
        """
        try:
            import re

            if not re.match(r'^\d{4}-\d{2}-\d{2}$', date):
                return False
            datetime.strptime(date, "%Y-%m-%d")

            file_path = self.data_dir / f"{date}.json"
            save_data = self._build_day_payload(date, data)

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(save_data, f, indent=2, ensure_ascii=False, allow_nan=False)

            return True
        except Exception as e:
            print(f"Error saving date {date}: {e}")
            return False
    
    def load_today(self) -> Dict[str, float]:
        """
        Load today's tracking data
        
        Returns:
            Dictionary mapping app names to seconds spent
        """
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            file_path = self.data_dir / f"{today}.json"
            
            if not file_path.exists():
                return {}
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract app times
            return {
                app: info["time"]
                for app, info in data.get("apps", {}).items()
            }
        
        except Exception as e:
            print(f"Error loading today's data: {e}")
            return {}
    
    def load_date(self, date: str) -> Optional[Dict]:
        """
        Load data for a specific date
        
        Args:
            date: Date string in YYYY-MM-DD format
        
        Returns:
            Full data structure for that date, or None if not found
        """
        try:
            # Sanitize date to prevent path traversal
            import re
            if not re.match(r'^\d{4}-\d{2}-\d{2}$', date):
                print(f"Invalid date format: {date}")
                return None
            
            # Use Path to prevent traversal
            file_path = self.data_dir / f"{date}.json"

            if not file_path.exists():
                return None
            
            # Check file size to prevent loading malicious large files.
            file_size = file_path.stat().st_size
            if file_size > self.MAX_DATA_FILE_BYTES:
                print(f"Warning: File {date}.json is too large ({file_size} bytes), skipping")
                return None
            
            with open(file_path, 'r', encoding='utf-8') as f:
                return self._normalize_day_payload(date, json.load(f))
        
        except Exception as e:
            print(f"Error loading date {date}: {e}")
            return None
    
    def get_all_dates(self) -> List[str]:
        """
        Get list of all dates with tracking data
        
        Returns:
            Sorted list of date strings (newest first)
        """
        try:
            dates = []
            
            for file_path in self.data_dir.glob("*.json"):
                # Extract date from filename
                date_str = file_path.stem
                
                # Validate format
                try:
                    datetime.strptime(date_str, "%Y-%m-%d")
                    dates.append(date_str)
                except ValueError:
                    continue
            
            # Sort newest first
            return sorted(dates, reverse=True)
        
        except Exception as e:
            print(f"Error getting dates: {e}")
            return []
    
    def get_date_range(self, days: int = 7) -> List[Dict]:
        """
        Get data for the last N days
        
        Args:
            days: Number of days to retrieve
        
        Returns:
            List of data dictionaries for each day
        """
        try:
            result = []
            
            for i in range(days):
                date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
                data = self.load_date(date)
                
                if data:
                    result.append(data)
            
            return result
        
        except Exception as e:
            print(f"Error getting date range: {e}")
            return []

    def load_between(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Load data between two dates, inclusive.
        """
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d")
            end = datetime.strptime(end_date, "%Y-%m-%d")
            if end < start:
                start, end = end, start

            result = []
            current = start
            while current <= end:
                data = self.load_date(current.strftime("%Y-%m-%d"))
                if data:
                    result.append(data)
                current += timedelta(days=1)
            return result
        except Exception as e:
            print(f"Error loading date range: {e}")
            return []

    def get_range_summary(self, start_date: str, end_date: str) -> Dict:
        """
        Aggregate app usage between two dates, inclusive.
        """
        days = self.load_between(start_date, end_date)
        app_totals = defaultdict(float)

        for day in days:
            for app, info in day.get("apps", {}).items():
                app_totals[app] += float(info.get("time", 0))

        total_time = sum(app_totals.values())
        sorted_apps = sorted(app_totals.items(), key=lambda item: item[1], reverse=True)

        return {
            "start_date": start_date,
            "end_date": end_date,
            "tracked_days": len(days),
            "total_time": total_time,
            "app_count": len(app_totals),
            "apps": [
                {
                    "name": app,
                    "time": seconds,
                    "percentage": (seconds / total_time * 100) if total_time > 0 else 0,
                }
                for app, seconds in sorted_apps
            ],
        }

    def get_tracking_streak(self) -> Dict[str, int | str | None]:
        """
        Return current and best streak information based on saved tracking days.
        """
        dates = sorted(self.get_all_dates())
        tracked_dates = []
        for date_str in dates:
            day = self.load_date(date_str)
            if day and float(day.get("total_time", 0)) > 0:
                tracked_dates.append(date_str)

        if not tracked_dates:
            return {"current": 0, "best": 0, "latest": None}

        tracked = {datetime.strptime(d, "%Y-%m-%d").date() for d in tracked_dates}
        latest = max(tracked)

        current = 0
        cursor = latest
        while cursor in tracked:
            current += 1
            cursor -= timedelta(days=1)

        best = 0
        run = 0
        previous = None
        for day in sorted(tracked):
            if previous and (day - previous).days == 1:
                run += 1
            else:
                run = 1
            best = max(best, run)
            previous = day

        return {
            "current": current,
            "best": best,
            "latest": latest.strftime("%Y-%m-%d"),
        }
    
    def get_app_summary(self, days: Optional[int] = None) -> Dict[str, float]:
        """
        Get summary of time spent per app across multiple days
        
        Args:
            days: Number of days to include (None = all time)
        
        Returns:
            Dictionary mapping app names to total seconds
        """
        try:
            app_totals = defaultdict(float)
            
            if days:
                # Get specific date range
                date_data = self.get_date_range(days)
            else:
                # Get all dates
                all_dates = self.get_all_dates()
                date_data = []
                for date in all_dates:
                    day = self.load_date(date)
                    if day:
                        date_data.append(day)
            
            # Aggregate app times
            for day_data in date_data:
                if not day_data or "apps" not in day_data:
                    continue
                
                for app, info in day_data["apps"].items():
                    app_totals[app] += info["time"]
            
            return dict(app_totals)
        
        except Exception as e:
            print(f"Error getting app summary: {e}")
            return {}
    
    def export_all(self, output_file: Optional[str] = None) -> str:
        """
        Export all data to a single JSON file
        
        Args:
            output_file: Optional output file path
        
        Returns:
            Path to exported file
        """
        try:
            # Default filename
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"trackly_export_{timestamp}.json"
            
            # Collect all data
            all_dates = self.get_all_dates()
            export_data = {
                "export_date": datetime.now().isoformat(),
                "total_days": len(all_dates),
                "date_range": {
                    "first": all_dates[-1] if all_dates else None,
                    "last": all_dates[0] if all_dates else None
                },
                "days": []
            }
            
            for date in all_dates:
                day_data = self.load_date(date)
                if day_data:
                    export_data["days"].append(day_data)
            
            # Write export file
            output_path = Path(output_file)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False, allow_nan=False)
            
            return str(output_path.absolute())
        
        except Exception as e:
            raise RuntimeError(f"Export failed: {e}")

    def export_csv(self, output_file: Optional[str] = None) -> str:
        """
        Export all data to CSV.
        """
        try:
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"trackly_export_{timestamp}.csv"

            output_path = Path(output_file)
            all_dates = self.get_all_dates()

            with open(output_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=[
                        "date",
                        "app",
                        "seconds",
                        "hours",
                        "percentage",
                        "last_updated",
                    ],
                )
                writer.writeheader()
                for date in all_dates:
                    day_data = self.load_date(date)
                    if not day_data:
                        continue
                    for app, info in day_data.get("apps", {}).items():
                        seconds = float(info.get("time", 0))
                        writer.writerow(
                            {
                                "date": date,
                                "app": app,
                                "seconds": round(seconds, 3),
                                "hours": round(seconds / 3600, 4),
                                "percentage": round(float(info.get("percentage", 0)), 2),
                                "last_updated": day_data.get("last_updated", ""),
                            }
                        )

            return str(output_path.absolute())
        except Exception as e:
            raise RuntimeError(f"CSV export failed: {e}")

    def import_csv(self, input_file: str, merge: bool = True) -> Dict[str, int]:
        """
        Import tracking data from a Trackly CSV export.

        Expected columns: date, app, seconds
        """
        input_path = Path(input_file)
        if input_path.suffix.lower() != ".csv":
            raise ValueError("Input file must be a .csv file")
        if not input_path.exists():
            raise FileNotFoundError(input_file)
        if input_path.stat().st_size > self.MAX_DATA_FILE_BYTES:
            raise ValueError("CSV file is too large")

        imported_rows = 0
        touched_dates = set()
        pending: Dict[str, Dict[str, float]] = {}

        with open(input_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            required = {"date", "app", "seconds"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                raise ValueError("CSV must include date, app, and seconds columns")

            for row in reader:
                date = (row.get("date") or "").strip()
                app = " ".join((row.get("app") or "").split()).strip()
                if not date or not app:
                    continue
                datetime.strptime(date, "%Y-%m-%d")
                seconds = self._clean_seconds(row.get("seconds") or 0)
                if seconds <= 0:
                    continue

                if date not in pending:
                    if merge:
                        pending[date] = self._app_times_from_day(self.load_date(date))
                    else:
                        pending[date] = {}
                pending[date][app] = min(
                    self.MAX_APP_SECONDS_PER_DAY,
                    pending[date].get(app, 0.0) + seconds,
                )
                imported_rows += 1
                touched_dates.add(date)

        for date, data in pending.items():
            self.save_date(date, data)

        return {"rows": imported_rows, "dates": len(touched_dates)}

    def apply_correction(self, date: str, app_name: str, seconds_delta: float) -> Dict:
        """
        Add or subtract tracked time for an app on a date.
        """
        import re

        if not re.match(r'^\d{4}-\d{2}-\d{2}$', date):
            raise ValueError("Date must use YYYY-MM-DD format")
        datetime.strptime(date, "%Y-%m-%d")

        app = " ".join((app_name or "").split()).strip()
        if not app:
            raise ValueError("Application name is required")

        try:
            delta = float(seconds_delta)
        except (TypeError, ValueError):
            raise ValueError("Correction must be a valid duration")
        if not math.isfinite(delta):
            raise ValueError("Correction must be a finite duration")

        current = self._app_times_from_day(self.load_date(date))
        current[app] = max(
            0.0,
            min(self.MAX_APP_SECONDS_PER_DAY, current.get(app, 0.0) + delta),
        )
        if current[app] <= 0:
            current.pop(app, None)

        if not self.save_date(date, current):
            raise RuntimeError("Could not save correction")

        return self.load_date(date) or {}

    @staticmethod
    def _app_times_from_day(day_data: Optional[Dict]) -> Dict[str, float]:
        if not day_data:
            return {}
        return {
            app: DataStorage._clean_seconds(info.get("time", 0) if isinstance(info, dict) else info)
            for app, info in day_data.get("apps", {}).items()
            if DataStorage._clean_seconds(info.get("time", 0) if isinstance(info, dict) else info) > 0
        }

    @classmethod
    def _build_day_payload(
        cls,
        date: str,
        data: Dict[str, float],
        last_updated: Optional[str] = None,
    ) -> Dict:
        clean_data = cls._clean_app_times(data)
        total = sum(clean_data.values())
        return {
            "date": date,
            "last_updated": last_updated or datetime.now().isoformat(),
            "total_time": total,
            "app_count": len(clean_data),
            "apps": {
                app: {
                    "time": seconds,
                    "percentage": (seconds / total * 100) if total > 0 else 0,
                }
                for app, seconds in clean_data.items()
            },
        }

    @classmethod
    def _normalize_day_payload(cls, fallback_date: str, raw: Dict) -> Optional[Dict]:
        if not isinstance(raw, dict):
            return None

        date_value = raw.get("date") if isinstance(raw.get("date"), str) else fallback_date
        try:
            datetime.strptime(date_value, "%Y-%m-%d")
        except ValueError:
            date_value = fallback_date

        raw_apps = raw.get("apps", {})
        app_times: Dict[str, float] = {}
        if isinstance(raw_apps, dict):
            for app, info in raw_apps.items():
                seconds = info.get("time", 0) if isinstance(info, dict) else info
                clean_app = cls._clean_app_name(app)
                clean_seconds = cls._clean_seconds(seconds)
                if clean_app and clean_seconds > 0:
                    app_times[clean_app] = clean_seconds

        last_updated = raw.get("last_updated")
        if not isinstance(last_updated, str):
            last_updated = None
        return cls._build_day_payload(date_value, app_times, last_updated=last_updated)

    @classmethod
    def _clean_app_times(cls, data: Dict[str, float]) -> Dict[str, float]:
        clean_data: Dict[str, float] = {}
        for app, seconds in data.items():
            clean_app = cls._clean_app_name(app)
            clean_seconds = cls._clean_seconds(seconds)
            if clean_app and clean_seconds > 0:
                clean_data[clean_app] = clean_data.get(clean_app, 0.0) + clean_seconds
                clean_data[clean_app] = min(
                    clean_data[clean_app],
                    cls.MAX_APP_SECONDS_PER_DAY,
                )
        return clean_data

    @classmethod
    def _clean_app_name(cls, value: object) -> str:
        clean = " ".join(str(value or "").split()).strip()
        if len(clean) > cls.MAX_APP_NAME_LENGTH:
            clean = clean[: cls.MAX_APP_NAME_LENGTH].rstrip()
        return clean

    @classmethod
    def _clean_seconds(cls, value: object) -> float:
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            return 0.0
        if not math.isfinite(seconds):
            return 0.0
        return max(0.0, min(seconds, cls.MAX_APP_SECONDS_PER_DAY))
    
    def clear_all_data(self) -> bool:
        """
        Delete all tracking data (with caution!)
        
        Returns:
            True if successful
        """
        try:
            # Delete all JSON files
            for file_path in self.data_dir.glob("*.json"):
                file_path.unlink()
            
            # Delete metadata
            if self.metadata_file.exists():
                self.metadata_file.unlink()
            
            return True
        
        except Exception as e:
            print(f"Error clearing data: {e}")
            return False
    
    def get_storage_info(self) -> Dict:
        """Get information about storage location and size"""
        try:
            total_size = sum(
                f.stat().st_size 
                for f in self.data_dir.glob("*.json")
            )
            
            file_count = len(list(self.data_dir.glob("*.json")))
            
            return {
                "location": str(self.data_dir.absolute()),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / (1024 * 1024), 2),
                "file_count": file_count,
                "exists": self.data_dir.exists()
            }
        
        except Exception as e:
            return {
                "error": str(e),
                "location": str(self.data_dir.absolute())
            }
