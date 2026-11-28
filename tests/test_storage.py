import builtins
import csv
import json
from datetime import datetime, timedelta

import pytest

from backend.storage import DataStorage
from unittest.mock import patch


def test_correction_and_csv_round_trip(tmp_path):
    source = DataStorage(str(tmp_path / "source"))
    source.apply_correction("2026-05-28", "Visual Studio Code", 1800)

    csv_path = source.export_csv(str(tmp_path / "trackly.csv"))

    target = DataStorage(str(tmp_path / "target"))
    result = target.import_csv(csv_path)
    day = target.load_date("2026-05-28")

    assert result == {"rows": 1, "dates": 1}
    assert day is not None
    assert day["total_time"] == 1800
    assert day["apps"]["Visual Studio Code"]["time"] == 1800


def test_date_range_reads_only_existing_history(tmp_path):
    storage = DataStorage(str(tmp_path))
    storage.save_date("2026-05-15", {"Editor": 60})
    with patch.object(storage, "load_date", wraps=storage.load_date) as read:
        result = storage.load_between("2026-05-01", "2026-05-31")
    assert len(result) == 1
    assert read.call_count == 1


def test_range_report_handles_history_deleted_after_scan(tmp_path, monkeypatch):
    storage = DataStorage(str(tmp_path))
    storage.save_date("2026-05-15", {"Editor": 60})
    scan = storage.get_all_dates

    def clear_after_scan():
        dates = scan()
        assert storage.clear_all_data()
        return dates

    monkeypatch.setattr(storage, "get_all_dates", clear_after_scan)
    assert storage.get_range_summary("2026-05-01", "2026-05-31")["apps"] == []


def test_interrupted_csv_export_preserves_previous_export(tmp_path, monkeypatch):
    import csv
    import pytest

    storage = DataStorage(str(tmp_path / "data"))
    storage.save_date("2026-05-15", {"Editor": 60})
    export = tmp_path / "report.csv"
    export.write_text("previous export", encoding="utf-8")

    def interrupted(self, row):
        raise OSError("disk full")

    monkeypatch.setattr(csv.DictWriter, "writerow", interrupted)
    with pytest.raises(RuntimeError, match="disk full"):
        storage.export_csv(str(export))
    assert export.read_text(encoding="utf-8") == "previous export"


def test_stored_activity_names_cannot_keep_terminal_control_codes(tmp_path):
    storage = DataStorage(str(tmp_path))
    assert storage.save_date("2026-05-15", {"App\x1b]52;c;TEST\x07": 1})
    names = storage.load_date("2026-05-15")["apps"]
    assert all("\x1b" not in name and "\x07" not in name for name in names)


def test_range_summary_and_streak(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    storage.save_date(yesterday, {"Visual Studio Code": 3600})
    storage.save_date(today, {"PyCharm": 1800})

    summary = storage.get_range_summary(yesterday, today)
    streak = storage.get_tracking_streak()

    assert summary["total_time"] == 5400
    assert summary["tracked_days"] == 2
    assert streak["current"] == 2
    assert streak["best"] == 2


def test_csv_import_ignores_non_finite_seconds(tmp_path):
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text(
        "date,app,seconds\n"
        "2026-05-28,Visual Studio Code,inf\n"
        "2026-05-28,PyCharm,nan\n",
        encoding="utf-8",
    )
    storage = DataStorage(str(tmp_path / "data"))

    result = storage.import_csv(str(csv_path))

    assert result == {"rows": 0, "dates": 0}
    assert storage.load_date("2026-05-28") is None


@pytest.mark.parametrize("save_method", ["save_date", "save_today"])
def test_failed_serialization_preserves_existing_day(tmp_path, monkeypatch, save_method):
    storage = DataStorage(str(tmp_path / "data"))
    date = datetime.now().strftime("%Y-%m-%d")
    assert storage.save_date(date, {"Editor": 100})
    path = storage.data_dir / f"{date}.json"
    before = path.read_bytes()

    def partial_dump(payload, stream, **kwargs):
        stream.write('{"partial":')
        raise ValueError("serialization failed")

    monkeypatch.setattr(json, "dump", partial_dump)
    args = (date, {"Browser": 10}) if save_method == "save_date" else ({"Browser": 10},)
    assert getattr(storage, save_method)(*args) is False
    assert path.read_bytes() == before
    assert list(storage.data_dir.iterdir()) == [path]


def test_load_today_uses_normalized_bounded_reader(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    date = datetime.now().strftime("%Y-%m-%d")
    path = storage.data_dir / f"{date}.json"
    path.write_text(
        '{"apps":{"Editor":{"time":"bad"},"Browser":{"time":NaN},'
        '" Terminal ":{"time":20},"Terminal":{"time":30}}}',
        encoding="utf-8",
    )
    assert storage.load_today() == {"Terminal": 50}
    storage.MAX_DATA_FILE_BYTES = 1
    with pytest.raises(ValueError):
        storage.load_today()


@pytest.mark.parametrize("content", ["{", "[]", '{"apps":[]}', "{}"])
def test_corrupt_history_is_not_empty_or_overwritten(tmp_path, content):
    storage = DataStorage(str(tmp_path / "data"))
    date = datetime.now().strftime("%Y-%m-%d")
    path = storage.data_dir / f"{date}.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load_today()
    with pytest.raises(ValueError):
        storage.apply_correction(date, "Browser", 10)
    assert path.read_text(encoding="utf-8") == content


def test_unreadable_history_cannot_be_corrected(tmp_path, monkeypatch):
    storage = DataStorage(str(tmp_path / "data"))
    date = "2026-05-28"
    assert storage.save_date(date, {"Editor": 100})
    path = storage.data_dir / f"{date}.json"
    before = path.read_bytes()
    original_open = builtins.open

    def denied_open(file, mode="r", *args, **kwargs):
        if file == path and mode == "r":
            raise PermissionError("denied")
        return original_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", denied_open)
    with pytest.raises(OSError):
        storage.apply_correction(date, "Browser", 10)
    assert path.read_bytes() == before


def test_csv_import_reports_save_failure(tmp_path, monkeypatch):
    storage = DataStorage(str(tmp_path / "data"))
    path = tmp_path / "import.csv"
    path.write_text("date,app,seconds\n2026-05-28,Editor,10\n", encoding="utf-8")
    monkeypatch.setattr(storage, "save_date", lambda *args: False)
    with pytest.raises(RuntimeError):
        storage.import_csv(str(path))


@pytest.mark.parametrize("bad_date", ["2026-5-28", "2026-05-28x", "2026-02-30"])
def test_csv_validates_every_date_before_writing(tmp_path, bad_date):
    storage = DataStorage(str(tmp_path / "data"))
    path = tmp_path / "import.csv"
    path.write_text(
        f"date,app,seconds\n2026-05-28,Editor,10\n{bad_date},Browser,20\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        storage.import_csv(str(path))
    assert storage.get_all_dates() == []


@pytest.mark.parametrize("bad_row", [",Browser,20", "2026-05-28,,20"])
def test_csv_rejects_incomplete_rows_before_writing(tmp_path, bad_row):
    storage = DataStorage(str(tmp_path / "data"))
    path = tmp_path / "import.csv"
    path.write_text(
        f"date,app,seconds\n2026-05-28,Editor,10\n{bad_row}\n", encoding="utf-8"
    )
    with pytest.raises(ValueError):
        storage.import_csv(str(path))
    assert storage.get_all_dates() == []


def test_negative_correction_normalizes_long_label_before_lookup(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    label = "E" * 250
    assert storage.save_date("2026-05-28", {label: 100})
    day = storage.apply_correction("2026-05-28", label, -10)
    assert day["apps"]["E" * 200]["time"] == 90


def test_import_merges_labels_after_normalization(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    label = "E" * 250
    assert storage.save_date("2026-05-28", {label: 100})
    path = tmp_path / "import.csv"
    path.write_text(f"date,app,seconds\n2026-05-28,{label},10\n", encoding="utf-8")
    storage.import_csv(str(path))
    assert storage.load_date("2026-05-28")["total_time"] == 110


@pytest.mark.parametrize("export_method", ["export_all", "export_csv"])
@pytest.mark.parametrize(
    "destination",
    ["data/2026-05-28.json", "config.json", "metadata.json", "config.lock",
     "process_state.json", "trackly.pid", "tracker.lock", "stop_request.json", "CONFIG.JSON"],
)
def test_exports_refuse_managed_files(tmp_path, export_method, destination):
    storage = DataStorage(str(tmp_path / "data"))
    assert storage.save_date("2026-05-28", {"Editor": 100})
    output = tmp_path / destination
    if output.parent != storage.data_dir:
        output.write_text("protected", encoding="utf-8")
    before = output.read_bytes()
    with pytest.raises((ValueError, RuntimeError)):
        getattr(storage, export_method)(str(output))
    assert output.read_bytes() == before


def test_relative_export_cannot_replace_daily_history(tmp_path, monkeypatch):
    storage = DataStorage(str(tmp_path / "data"))
    assert storage.save_date("2026-05-28", {"Editor": 100})
    monkeypatch.chdir(storage.data_dir)
    with pytest.raises((ValueError, RuntimeError)):
        storage.export_all("2026-05-28.json")
    assert storage.load_date("2026-05-28")["total_time"] == 100


def test_csv_export_cannot_replace_history_through_hardlink(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    assert storage.save_date("2026-05-28", {"Editor": 100})
    output = tmp_path / "alias.csv"
    output.hardlink_to(storage.data_dir / "2026-05-28.json")
    with pytest.raises((ValueError, RuntimeError)):
        storage.export_csv(str(output))
    assert storage.load_date("2026-05-28")["total_time"] == 100


def test_failed_json_export_preserves_existing_output(tmp_path, monkeypatch):
    storage = DataStorage(str(tmp_path / "data"))
    output = tmp_path / "export.json"
    output.write_text("old export", encoding="utf-8")

    def partial_dump(payload, stream, **kwargs):
        stream.write('{"partial":')
        raise ValueError("serialization failed")

    monkeypatch.setattr(json, "dump", partial_dump)
    with pytest.raises(RuntimeError):
        storage.export_all(str(output))
    assert output.read_text(encoding="utf-8") == "old export"


@pytest.mark.parametrize("label", ["=1+1", "+1", "-1", "@SUM(1)", "'=literal",
                                        "'ordinary", "  =1+1", "normal"])
def test_csv_formula_text_is_inert_and_round_trips(tmp_path, label):
    source = DataStorage(str(tmp_path / "source"))
    date = "2026-05-28"
    assert source.save_date(date, {label: 100})
    path = source.data_dir / f"{date}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["last_updated"] = "=1+1"
    path.write_text(json.dumps(payload), encoding="utf-8")
    exported = source.export_csv(str(tmp_path / "export.csv"))
    with open(exported, encoding="utf-8", newline="") as stream:
        row = next(csv.DictReader(stream))
    assert not row["app"].lstrip().startswith(("=", "+", "-", "@"))
    assert row["last_updated"] == "'=1+1"
    target = DataStorage(str(tmp_path / "target"))
    assert target.import_csv(exported) == {"rows": 1, "dates": 1}
    assert target.load_date(date)["apps"] == source.load_date(date)["apps"]


def test_old_streak_is_not_current(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    storage.save_date("2000-01-01", {"Editor": 100})
    storage.save_date("2000-01-02", {"Editor": 100})
    assert storage.get_tracking_streak() == {
        "current": 0, "best": 2, "latest": "2000-01-02"
    }


def test_yesterdays_streak_is_current(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    storage.save_date(yesterday, {"Editor": 100})
    assert storage.get_tracking_streak()["current"] == 1
