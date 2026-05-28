"""
Persistent user settings for Trackly.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict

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


class ConfigStore:
    """Load and save Trackly configuration next to the data directory."""

    VALID_PRIVACY_MODES = {"app_only", "browser_tabs", "titles"}

    def __init__(self) -> None:
        data_dir = Path(get_data_directory())
        self.config_file = data_dir.parent / "config.json"
        self.config_file.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> TrackerConfig:
        if not self.config_file.exists():
            config = TrackerConfig()
            self.save(config)
            return config

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                raw = json.load(f)
            return self._coerce(raw)
        except Exception:
            return TrackerConfig()

    def save(self, config: TrackerConfig) -> None:
        clean = self._coerce(asdict(config))
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(asdict(clean), f, indent=2)

    def update(self, **changes: Any) -> TrackerConfig:
        config = self.load()
        for key, value in changes.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config = self._coerce(asdict(config))
        self.save(config)
        return config

    def _coerce(self, raw: Dict[str, Any]) -> TrackerConfig:
        config = TrackerConfig()

        mode = str(raw.get("privacy_mode", config.privacy_mode)).lower()
        if mode in self.VALID_PRIVACY_MODES:
            config.privacy_mode = mode

        config.idle_detection_enabled = bool(
            raw.get("idle_detection_enabled", config.idle_detection_enabled)
        )
        config.browser_tab_tracking_enabled = bool(
            raw.get(
                "browser_tab_tracking_enabled",
                config.browser_tab_tracking_enabled,
            )
        )
        config.count_idle_grace = bool(raw.get("count_idle_grace", config.count_idle_grace))

        try:
            threshold = int(raw.get("idle_threshold_seconds", config.idle_threshold_seconds))
            config.idle_threshold_seconds = max(30, min(threshold, 24 * 60 * 60))
        except (TypeError, ValueError):
            pass

        if config.privacy_mode == "browser_tabs":
            config.browser_tab_tracking_enabled = True

        return config
