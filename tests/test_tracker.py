from backend.config import TrackerConfig
from backend.tracker import TimeTracker


def test_app_only_privacy_excludes_window_titles():
    tracker = TimeTracker(None, config=TrackerConfig())

    assert tracker._build_activity_label("Google Chrome", "Private Page") == "Google Chrome"


def test_browser_tabs_privacy_only_includes_browser_titles():
    tracker = TimeTracker(
        None,
        config=TrackerConfig(
            privacy_mode="browser_tabs",
            browser_tab_tracking_enabled=True,
        ),
    )

    assert tracker._build_activity_label("Google Chrome", "Docs") == "Google Chrome | Docs"
    assert tracker._build_activity_label("Visual Studio Code", "secret.py") == "Visual Studio Code"
