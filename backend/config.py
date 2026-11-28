"""
Persistent user settings for Trackly.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from backend.file_lock import FileLock
from backend.file_utils import atomic_write_json

from backend.platform_utils import get_data_directory


@dataclass
class TrackerConfig:
    """
    Runtime tracking preferences.

    privacy_mode:
        app_only      -> store only application names
        browser_tabs  -> store window titles only for known browsers
        titles        -> store all window titles
    """

    privacy_mode: str = "app_only"
    idle_detection_enabled: bool = True
    idle_threshold_seconds: int = 300
    count_idle_grace: bool = True
    browser_tab_tracking_enabled: bool = False
    categories: Dict[str, List[str]] = field(
        default_factory=lambda: {
            "coding": [
                "Visual Studio Code",
                "VS Code",
                "PyCharm",
                "IntelliJ IDEA",
                "WebStorm",
                "Neovim",
                "Vim",
            ]
        }
    )
    daily_goals: Dict[str, int] = field(default_factory=dict)


class ConfigStore:
    """Load and save Trackly configuration next to the data directory."""

    VALID_PRIVACY_MODES = {"app_only", "browser_tabs", "titles"}

    def __init__(self) -> None:
        data_dir = Path(get_data_directory())
        self.config_file = data_dir.parent / "config.json"
        self.config_file.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> TrackerConfig:
        with FileLock(self.config_file.with_suffix(".lock")):
            return self._load_unlocked()

    def _load_unlocked(self) -> TrackerConfig:
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                raw = json.load(f)
            return self._coerce(raw)
        except FileNotFoundError:
            config = TrackerConfig()
            self._save_unlocked(config)
            return config
        except ValueError as exc:
            raise ValueError(f"Invalid configuration in {self.config_file}: {exc}") from exc

    def save(self, config: TrackerConfig) -> None:
        with FileLock(self.config_file.with_suffix(".lock")):
            self._save_unlocked(config)

    def _save_unlocked(self, config: TrackerConfig) -> None:
        clean = self._coerce(asdict(config))
        atomic_write_json(self.config_file, asdict(clean))

    def update(self, **changes: Any) -> TrackerConfig:
        with FileLock(self.config_file.with_suffix(".lock")):
            raw = asdict(self._load_unlocked())
            for key, value in changes.items():
                if key in raw:
                    raw[key] = value
            config = self._coerce(raw)
            self._save_unlocked(config)
            return config

    def _coerce(self, raw: Dict[str, Any]) -> TrackerConfig:
        if not isinstance(raw, dict):
            raise ValueError("Expected a JSON object")
        config = TrackerConfig()

        mode = str(raw.get("privacy_mode", config.privacy_mode)).lower()
        if mode in self.VALID_PRIVACY_MODES:
            config.privacy_mode = mode

        for key in ("idle_detection_enabled", "browser_tab_tracking_enabled", "count_idle_grace"):
            value = raw.get(key)
            if isinstance(value, bool):
                setattr(config, key, value)

        try:
            threshold = int(raw.get("idle_threshold_seconds", config.idle_threshold_seconds))
            config.idle_threshold_seconds = max(30, min(threshold, 24 * 60 * 60))
        except (TypeError, ValueError, OverflowError):
            pass

        config.categories = self._coerce_categories(raw.get("categories", config.categories))
        config.daily_goals = self._coerce_goals(raw.get("daily_goals", config.daily_goals))

        return config

    @staticmethod
    def _coerce_categories(raw: Any) -> Dict[str, List[str]]:
        if not isinstance(raw, dict):
            return TrackerConfig().categories

        categories: Dict[str, List[str]] = {}
        for name, apps in raw.items():
            key = " ".join(str(name).strip().lower().replace("_", "-").split())
            if not key:
                continue
            if not isinstance(apps, list):
                continue
            clean_apps = []
            for app in apps:
                value = " ".join(str(app).strip().split())
                if value and value.lower() not in {a.lower() for a in clean_apps}:
                    clean_apps.append(value)
            if clean_apps:
                categories[key] = clean_apps

        return categories

    @staticmethod
    def _coerce_goals(raw: Any) -> Dict[str, int]:
        if not isinstance(raw, dict):
            return {}

        goals: Dict[str, int] = {}
        for target, seconds in raw.items():
            key = " ".join(str(target).strip().lower().replace("_", "-").split())
            if not key:
                continue
            try:
                clean_seconds = int(seconds)
            except (TypeError, ValueError, OverflowError):
                continue
            if clean_seconds > 0:
                goals[key] = min(clean_seconds, 24 * 60 * 60)
        return goals
