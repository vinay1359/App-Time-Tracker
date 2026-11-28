from backend.config import TrackerConfig
from backend.tracker import TimeTracker
from backend.storage import DataStorage

from datetime import datetime, timedelta
from threading import Event, Thread

import pytest


class Clock:
    def __init__(self):
        self.wall = datetime(2026, 11, 27, 12)
        self.monotonic = 1000.0
        self.idle = 0.0
        self.window = ("Editor", "document")

    def advance(self, seconds):
        self.wall += timedelta(seconds=seconds)
        self.monotonic += seconds


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock.wall

    class NoThread:
        def __init__(self, **kwargs):
            pass

        def start(self):
            pass

        def is_alive(self):
            return False

    monkeypatch.setattr("backend.tracker.datetime", FrozenDatetime)
    monkeypatch.setattr("backend.storage.datetime", FrozenDatetime)
    monkeypatch.setattr("backend.tracker.time.monotonic", lambda: clock.monotonic)
    monkeypatch.setattr("backend.tracker.threading.Thread", NoThread)
    monkeypatch.setattr("backend.tracker.get_idle_seconds", lambda: clock.idle)
    monkeypatch.setattr("backend.tracker.get_active_window_info", lambda: clock.window)
    return clock


def start_tracker(tmp_path, config=None):
    storage = DataStorage(str(tmp_path))
    tracker = TimeTracker(storage, config=config or TrackerConfig())
    tracker.start()
    tracker._check_active_window()
    return tracker, storage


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


def test_direct_browser_tabs_config_never_records_other_titles():
    tracker = TimeTracker(None, config=TrackerConfig(privacy_mode="browser_tabs"))
    assert tracker._build_activity_label("Editor", "secret.py") == "Editor"


def test_unknown_privacy_mode_does_not_enable_title_capture():
    tracker = TimeTracker(None, config=TrackerConfig(privacy_mode="invalid"))
    assert tracker._build_activity_label("Editor", "secret.py") == "Editor"


def test_browser_title_opt_out_never_persists_titles(tmp_path, clock):
    clock.window = ("Google Chrome", "Confidential document")
    tracker, storage = start_tracker(
        tmp_path, TrackerConfig(
            privacy_mode="browser_tabs", browser_tab_tracking_enabled=False,
        ),
    )
    clock.advance(2)
    tracker.stop()
    assert storage.load_today() == {"Google Chrome": 2}


def test_midnight_splits_time_without_copying_yesterdays_totals(tmp_path, clock):
    clock.wall = datetime(2026, 11, 27, 23, 59)
    DataStorage(str(tmp_path)).save_date("2026-11-27", {"Editor": 100})
    tracker, storage = start_tracker(tmp_path)
    for _ in range(60):
        clock.advance(2)
        tracker._check_active_window()
    tracker.stop()
    assert storage.load_date("2026-11-27")["total_time"] == 160
    assert storage.load_date("2026-11-28")["total_time"] == 60


def test_sleep_gap_does_not_become_active_time(tmp_path, clock):
    tracker, storage = start_tracker(tmp_path)
    clock.advance(7200)
    tracker._check_active_window()
    tracker.stop()
    assert sum(storage.load_today().values()) == 0


def test_clock_rollback_preserves_saved_usage(tmp_path, clock):
    storage = DataStorage(str(tmp_path))
    storage.save_today({"Editor": 1000})
    tracker, storage = start_tracker(tmp_path)
    clock.advance(2)
    clock.wall -= timedelta(hours=1)
    tracker._check_active_window()
    tracker.stop()
    assert storage.load_today() == {"Editor": 1002}


def test_no_idle_grace_retracts_idle_time_across_app_changes(tmp_path, clock):
    tracker, storage = start_tracker(
        tmp_path, TrackerConfig(count_idle_grace=False, idle_threshold_seconds=30)
    )
    for elapsed in range(2, 34, 2):
        clock.advance(2)
        clock.idle = elapsed
        if elapsed == 20:
            clock.window = ("Browser", "page")
        tracker._check_active_window()
    tracker.stop()
    assert storage.load_today() == {}


def test_missing_foreground_window_does_not_extend_last_app(tmp_path, clock):
    tracker, storage = start_tracker(tmp_path)
    clock.advance(2)
    clock.window = None
    tracker._check_active_window()
    for _ in range(10):
        clock.advance(2)
        tracker._check_active_window()
    tracker.stop()
    assert storage.load_today() == {"Editor": 2}


def test_session_summary_excludes_earlier_runs(tmp_path, clock):
    DataStorage(str(tmp_path)).save_today({"Editor": 100})
    tracker, storage = start_tracker(tmp_path)
    clock.advance(2)
    summary = tracker.stop()
    assert summary["total_tracked_time"] == 2
    assert storage.load_today() == {"Editor": 102}


def test_failed_final_save_is_not_reported_as_success(tmp_path, clock, monkeypatch):
    tracker, storage = start_tracker(tmp_path)
    clock.advance(2)
    monkeypatch.setattr(storage, "save_today", lambda *a, **kw: False)
    monkeypatch.setattr(storage, "save_date", lambda *a, **kw: False)
    with pytest.raises(RuntimeError, match="save"):
        tracker.stop()


def test_idle_grace_counts_only_the_grace_window(tmp_path, clock):
    tracker, storage = start_tracker(
        tmp_path, TrackerConfig(count_idle_grace=True, idle_threshold_seconds=30)
    )
    for elapsed in range(2, 42, 2):
        clock.advance(2)
        clock.idle = elapsed
        tracker._check_active_window()
    tracker.stop()
    assert storage.load_today() == {"Editor": 30}


def test_idle_retraction_preserves_old_history_across_midnight(tmp_path, clock):
    clock.wall = datetime(2026, 11, 27, 23, 59, 40)
    DataStorage(str(tmp_path)).save_today({"Editor": 100})
    tracker, storage = start_tracker(
        tmp_path, TrackerConfig(count_idle_grace=False, idle_threshold_seconds=30)
    )
    for elapsed in range(2, 34, 2):
        clock.advance(2)
        clock.idle = elapsed
        tracker._check_active_window()
    tracker.stop()
    assert storage.load_date("2026-11-27")["total_time"] == 100
    assert storage.load_today() == {}


def test_pause_and_resume_do_not_count_the_pause(tmp_path, clock):
    tracker, storage = start_tracker(tmp_path)
    clock.advance(2)
    tracker.pause()
    clock.advance(20)
    tracker.resume()
    tracker._check_active_window()
    clock.advance(2)
    tracker.stop()
    assert storage.load_today() == {"Editor": 4}


def test_stop_serializes_with_an_inflight_checkpoint(tmp_path, clock, monkeypatch):
    tracker, storage = start_tracker(tmp_path)
    entered, release, stopped = Event(), Event(), Event()
    save = storage.save_date

    def delayed_save(day, data):
        entered.set()
        assert release.wait(3), "checkpoint was not released"
        return save(day, data)

    monkeypatch.setattr(storage, "save_date", delayed_save)
    clock.advance(2)
    checkpoint = Thread(target=tracker._save_checkpoint)
    checkpoint.start()
    assert entered.wait(3), "checkpoint did not reach storage"
    clock.advance(2)

    def stop():
        tracker.stop()
        stopped.set()

    stopper = Thread(target=stop)
    stopper.start()
    try:
        assert not stopped.wait(0.1), "stop must wait for the in-flight write"
    finally:
        release.set()
        checkpoint.join(3)
        stopper.join(3)
    assert stopped.is_set()
    assert storage.load_today() == {"Editor": 4}


def test_failed_checkpoint_keeps_totals_for_retry(tmp_path, clock, monkeypatch):
    tracker, storage = start_tracker(tmp_path)
    save = storage.save_date
    clock.advance(2)
    monkeypatch.setattr(storage, "save_date", lambda *a, **kw: False)
    with pytest.raises(RuntimeError):
        tracker._save_checkpoint()
    assert tracker.last_error
    monkeypatch.setattr(storage, "save_date", save)
    tracker._save_checkpoint()
    assert tracker.last_error is None
    assert storage.load_today() == {"Editor": 2}


def test_stop_still_stops_if_next_days_history_is_unreadable(tmp_path, clock, monkeypatch):
    tracker, storage = start_tracker(tmp_path)
    clock.advance(2)
    tracker._check_active_window()
    clock.advance(24 * 60 * 60)
    read = storage.load_date

    def corrupt_next_day(day):
        if day == "2026-11-28":
            raise ValueError("next day is corrupt")
        return read(day)

    monkeypatch.setattr(storage, "load_date", corrupt_next_day)
    with pytest.raises((ValueError, RuntimeError), match="corrupt"):
        tracker.stop()
    assert tracker.is_running is False
    assert read("2026-11-27")["total_time"] == 2
