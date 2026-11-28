import json

import pytest

from backend.file_utils import atomic_write_json


def test_atomic_json_replacement(tmp_path):
    path = tmp_path / "day.json"
    path.write_text("old", encoding="utf-8")
    atomic_write_json(path, {"Editor": 100})
    assert json.loads(path.read_text(encoding="utf-8")) == {"Editor": 100}
    assert list(tmp_path.iterdir()) == [path]


def test_serialization_failure_keeps_original_and_cleans_temporary(tmp_path, monkeypatch):
    path = tmp_path / "day.json"
    path.write_text("original", encoding="utf-8")

    def partial_dump(payload, stream, **kwargs):
        stream.write('{"partial":')
        raise ValueError("serialization failed")

    monkeypatch.setattr(json, "dump", partial_dump)
    with pytest.raises(ValueError):
        atomic_write_json(path, {})
    assert path.read_text(encoding="utf-8") == "original"
    assert list(tmp_path.iterdir()) == [path]


def test_replace_failure_keeps_original_and_cleans_temporary(tmp_path, monkeypatch):
    path = tmp_path / "day.json"
    path.write_text("original", encoding="utf-8")

    def denied_replace(*args):
        raise PermissionError("denied")

    monkeypatch.setattr("backend.file_utils.os.replace", denied_replace)
    with pytest.raises(PermissionError):
        atomic_write_json(path, {})
    assert path.read_text(encoding="utf-8") == "original"
    assert list(tmp_path.iterdir()) == [path]
