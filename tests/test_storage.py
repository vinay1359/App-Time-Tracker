from backend.storage import DataStorage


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


def test_range_summary_and_streak(tmp_path):
    storage = DataStorage(str(tmp_path / "data"))
    storage.save_date("2026-05-27", {"Visual Studio Code": 3600})
    storage.save_date("2026-05-28", {"PyCharm": 1800})

    summary = storage.get_range_summary("2026-05-27", "2026-05-28")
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
