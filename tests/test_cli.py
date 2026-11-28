import os
import subprocess
import sys
from datetime import date
from io import StringIO
from types import SimpleNamespace

import pytest
from rich.console import Console

from backend.storage import DataStorage
from cli.commands import CommandHandler
from cli.formatters import create_app_table


@pytest.fixture
def handler(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr("backend.config.get_data_directory", lambda: str(tmp_path / "data"))
    return CommandHandler(
        None, DataStorage(str(tmp_path / "data")),
        SimpleNamespace(is_running=lambda: False),
    )


def test_removing_last_category_keeps_it_removed(handler):
    handler.categories(["remove", "coding"])
    assert handler.config_store.load().categories == {}


def test_app_goal_counts_all_window_titles(handler):
    assert handler._goal_current_seconds(
        "chrome", {"Chrome | A": 60, "Chrome | B": 120}, {}, 180
    ) == 180


def test_window_titles_render_as_literal_text():
    output = StringIO()
    Console(file=output, width=120).print(create_app_table([
        {"name": "App[/oops]", "time": 1, "percentage": 100}
    ]))
    assert "App[/oops]" in output.getvalue()


def test_window_titles_cannot_emit_terminal_control_sequences():
    output = StringIO()
    Console(file=output, force_terminal=True).print(create_app_table([
        {"name": "App\x1b]52;c;TEST\x07", "time": 1, "percentage": 100}
    ]))
    unsafe = "\x1b]52" in output.getvalue()
    assert not unsafe


@pytest.mark.parametrize("args", [
    ["--last", "7d", "ignored"],
    ["--from", "2026-05-28", "--to", "2026-05-01"],
    ["--from", "2026-05-28", "--unknown", "value"],
])
def test_report_rejects_invalid_arguments(handler, args):
    with pytest.raises(ValueError):
        handler._parse_report_range(args)


def test_report_defaults_to_last_seven_days(handler):
    start, end, _ = handler._parse_report_range([])
    assert end == date.today()
    assert (end - start).days == 6


def test_duration_rejects_overflow(handler):
    with pytest.raises(ValueError):
        handler._parse_duration("9" * 309 + "h")


@pytest.mark.parametrize("args", [
    ["does-not-exist"],
    ["[/invalid]"],
    ["goals", "set", "coding", "garbage"],
    ["goals", "set", "coding", "25h"],
    ["categories", "set", " ", "Chrome"],
    ["report", "--last", "0d"],
    ["export", "wrong.txt"],
    ["import-csv", "missing.csv"],
    ["start", "ignored"],
    ["clear", "ignored"],
    ["goals", "clear", "ignored"],
    ["idle", "off", "ignored"],
])
def test_invalid_cli_commands_fail_without_tracebacks(tmp_path, args):
    env = dict(
        os.environ, LOCALAPPDATA=str(tmp_path), APPDATA=str(tmp_path),
        XDG_DATA_HOME=str(tmp_path), XDG_CONFIG_HOME=str(tmp_path),
        HOME=str(tmp_path), USERPROFILE=str(tmp_path),
    )
    result = subprocess.run(
        [sys.executable, "-m", "trackly", *args],
        env=env, capture_output=True, text=True, timeout=15,
    )
    assert result.returncode != 0, result.stdout
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("command,args", [
    ("adjust", ["Chrome", "1m"]),
    ("import_csv", ["anything.csv"]),
    ("clear", []),
])
def test_history_mutations_refuse_a_running_tracker(handler, monkeypatch, command, args):
    handler.process_mgr.is_running = lambda: True
    monkeypatch.setattr(
        handler.storage, "apply_correction",
        lambda *a, **kw: pytest.fail("must not change history while tracking"),
    )
    monkeypatch.setattr(
        handler.storage, "import_csv",
        lambda *a, **kw: pytest.fail("must not change history while tracking"),
    )
    monkeypatch.setattr(
        "cli.commands.Confirm.ask",
        lambda *a, **kw: pytest.fail("must refuse before asking to delete history"),
    )
    with pytest.raises(SystemExit):
        getattr(handler, command)(*([args] if command == "adjust" else args))
