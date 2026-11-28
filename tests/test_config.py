import builtins
import json
import threading
from dataclasses import asdict

import pytest

from backend.config import ConfigStore, TrackerConfig


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.config.get_data_directory", lambda: str(tmp_path / "data"))
    return ConfigStore()


def test_empty_categories_survive_save_and_reload(store):
    store.update(categories={})
    assert store.load().categories == {}


def test_failed_config_serialization_preserves_settings(store, monkeypatch):
    store.save(TrackerConfig(privacy_mode="app_only"))
    before = store.config_file.read_bytes()

    def partial_dump(payload, stream, **kwargs):
        stream.write('{"partial":')
        raise ValueError("serialization failed")

    monkeypatch.setattr(json, "dump", partial_dump)
    with pytest.raises(ValueError):
        store.save(TrackerConfig(privacy_mode="titles"))
    assert store.config_file.read_bytes() == before


@pytest.mark.parametrize("content", ["{", "[]", "null"])
def test_corrupt_config_cannot_be_silently_replaced(store, content):
    store.config_file.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        store.load()
    with pytest.raises(ValueError):
        store.update(idle_threshold_seconds=100)
    assert store.config_file.read_text(encoding="utf-8") == content


def test_unreadable_config_update_fails_without_replacing_file(store, monkeypatch):
    store.save(TrackerConfig())
    before = store.config_file.read_bytes()
    original_open = builtins.open

    def denied_open(file, mode="r", *args, **kwargs):
        if file == store.config_file and mode == "r":
            raise PermissionError("denied")
        return original_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", denied_open)
    with pytest.raises(OSError):
        store.update(idle_threshold_seconds=100)
    assert store.config_file.read_bytes() == before


@pytest.mark.parametrize("value", ["false", "true", 1, [], {}, None])
@pytest.mark.parametrize("privacy_mode", ["app_only", "browser_tabs"])
def test_malformed_boolean_does_not_enable_capture(store, value, privacy_mode):
    raw = asdict(TrackerConfig(privacy_mode=privacy_mode))
    raw["browser_tab_tracking_enabled"] = value
    store.config_file.write_text(json.dumps(raw), encoding="utf-8")
    assert store.load().browser_tab_tracking_enabled is False


def test_explicit_browser_tracking_opt_out_survives_reload(store):
    store.save(TrackerConfig(privacy_mode="browser_tabs", browser_tab_tracking_enabled=False))
    assert store.load().browser_tab_tracking_enabled is False


def test_nonfinite_integers_do_not_reset_other_config(store):
    raw = asdict(TrackerConfig(privacy_mode="titles", categories={"custom": ["Editor"]}))
    raw["idle_threshold_seconds"] = float("inf")
    raw["daily_goals"] = {"bad": float("inf"), "good": 600}
    store.config_file.write_text(json.dumps(raw), encoding="utf-8")
    config = store.load()
    assert config.privacy_mode == "titles"
    assert config.categories == {"custom": ["Editor"]}
    assert config.idle_threshold_seconds == 300
    assert config.daily_goals == {"good": 600}


def test_concurrent_updates_preserve_newer_privacy_opt_out(store, monkeypatch):
    store.save(TrackerConfig(privacy_mode="titles"))
    loaded = threading.Event()
    proceed = threading.Event()
    opted_out = threading.Event()
    original_coerce = store._coerce
    errors = []

    def pause_after_read(raw):
        config = original_coerce(raw)
        if threading.current_thread().name == "category-update" and not loaded.is_set():
            loaded.set()
            if not proceed.wait(5):
                raise TimeoutError("test did not release update")
        return config

    monkeypatch.setattr(store, "_coerce", pause_after_read)

    def change_categories():
        try:
            store.update(categories={})
        except Exception as exc:
            errors.append(exc)

    def opt_out():
        try:
            ConfigStore().update(privacy_mode="app_only", browser_tab_tracking_enabled=False)
            opted_out.set()
        except Exception as exc:
            errors.append(exc)

    categories = threading.Thread(target=change_categories, name="category-update")
    privacy = threading.Thread(target=opt_out, name="privacy-update")
    categories.start()
    assert loaded.wait(5)
    privacy.start()
    opted_out.wait(0.2)
    proceed.set()
    categories.join(5)
    privacy.join(5)
    assert not categories.is_alive() and not privacy.is_alive()
    assert errors == []
    assert opted_out.is_set()
    config = store.load()
    assert config.privacy_mode == "app_only"
    assert config.categories == {}
