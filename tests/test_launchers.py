import json
import os
import subprocess
import sys
import venv
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend import autostart, tray_icon


@pytest.mark.skipif(sys.platform != "win32", reason="Requires real cmd.exe")
@pytest.mark.parametrize("subcommand", ["today", "status"])
def test_windows_tray_launcher_preserves_literal_paths(tmp_path, monkeypatch, subcommand):
    folder = tmp_path / "%TRACKLY_REVIEW_VAR% !literal! 日本語 & folder"
    folder.mkdir()
    script = folder / "capture args.py"
    output = folder / "argv.json"
    script.write_text(
        "import json, pathlib, sys\n"
        "pathlib.Path(sys.argv[1]).write_text(json.dumps({'executable': sys.executable, 'argv': sys.argv}))\n"
    )
    venv.EnvBuilder(with_pip=False).create(folder / "python")
    executable = folder / "python" / "Scripts" / "python.exe"
    monkeypatch.setattr(tray_icon, "get_trackly_cli_argv", lambda: [str(executable), str(script), str(output)])
    monkeypatch.setattr(tray_icon, "_log_tray_global", lambda message: None)
    monkeypatch.setenv("TRACKLY_REVIEW_VAR", "wrong-path")
    monkeypatch.setenv("literal", "wrong-exclamation-expansion")
    real_popen = subprocess.Popen
    children = []

    def run_and_close(command, **kwargs):
        # The production terminal stays open with /k; tests must close with /c.
        if isinstance(command, str):
            assert " /d /s /v:off /k " in command
            command = command.replace(" /k ", " /c ", 1)
        else:
            command = ["/c" if arg.lower() == "/k" else arg for arg in command]
        child = real_popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(subprocess, "Popen", run_and_close)
    tray_icon.open_terminal_with_trackly(subcommand)
    assert children
    stdout, stderr = children[0].communicate(timeout=10)
    assert children[0].returncode == 0, (stdout, stderr)
    assert json.loads(output.read_text()) == {
        "executable": str(executable),
        "argv": [str(script), str(output), subcommand],
    }


@pytest.mark.skipif(sys.platform != "win32", reason="Requires real cmd.exe")
def test_windows_autostart_preserves_percent_and_exclamation_paths(tmp_path, monkeypatch):
    folder = tmp_path / "%TRACKLY_TEST_EXPANSION% !literal! 日本語"
    folder.mkdir()
    script = folder / "capture.py"
    output = folder / "argv.json"
    script.write_text("import json, pathlib, sys\npathlib.Path(sys.argv[1]).write_text(json.dumps(sys.argv[2:]))\n")
    batch = tmp_path / "Trackly.cmd"
    batch.write_text(
        autostart._windows_cmd_content([sys.executable, str(script), str(output), "start"]),
        encoding="utf-8",
    )
    environment = dict(os.environ, TRACKLY_TEST_EXPANSION="wrong-path")
    result = subprocess.run(
        [tray_icon._windows_cmd_exe(), "/d", "/v:on", "/c", str(batch)],
        capture_output=True, env=environment, timeout=10,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert json.loads(output.read_text()) == ["start"]


def test_linux_desktop_exec_uses_desktop_entry_escaping():
    argv = ["/opt/Python Space/python", '/tmp/trackly "$`\\%file.py', "start"]
    content = autostart._linux_desktop_content(argv)
    assert 'Exec="/opt/Python Space/python" "/tmp/trackly \\\\"\\\\$\\\\`\\\\\\\\%%file.py" "start"\n' in content


@pytest.mark.parametrize("failure", ["import", "constructor"])
def test_optional_tray_errors_use_fallback(tmp_path, monkeypatch, failure):
    tracker = SimpleNamespace(is_running=True)
    storage = SimpleNamespace(data_dir=tmp_path / "data")
    process_manager = SimpleNamespace(get_process_info=lambda: None)
    fallbacks = []
    monkeypatch.setattr(tray_icon, "_fallback_sleep_loop", lambda instance: fallbacks.append(instance))
    if failure == "import":
        import builtins
        real_import = builtins.__import__

        def import_module(name, *args, **kwargs):
            if name == "pystray":
                raise OSError("display backend unavailable")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", import_module)
    else:
        class Menu:
            SEPARATOR = None

            def __init__(self, *args):
                pass

        def unavailable(*args, **kwargs):
            raise RuntimeError("tray backend unavailable")

        monkeypatch.setitem(sys.modules, "pystray", SimpleNamespace(
            Icon=unavailable, Menu=Menu, MenuItem=lambda *args, **kwargs: None,
        ))
        monkeypatch.setattr(tray_icon, "_create_icon_image", lambda: object())
    tray_icon.run_tray_or_fallback(tracker, process_manager, storage, [None])
    assert fallbacks == [tracker]


def test_stop_during_tray_construction_does_not_start_a_live_icon(tmp_path, monkeypatch):
    tracker = SimpleNamespace(is_running=True)
    storage = SimpleNamespace(data_dir=tmp_path / "data")
    process_manager = SimpleNamespace(get_process_info=lambda: None)
    live_at_setup = []

    class Menu:
        SEPARATOR = None

        def __init__(self, *args):
            pass

    class Icon:
        visible = False

        def __init__(self, *args, **kwargs):
            # A cooperative stop arrives before the icon is published.
            tracker.is_running = False

        def stop(self):
            self.visible = False

        def run(self, setup):
            setup(self)
            live_at_setup.append(self.visible)

    monkeypatch.setitem(sys.modules, "pystray", SimpleNamespace(
        Icon=Icon, Menu=Menu, MenuItem=lambda *args, **kwargs: None,
    ))
    monkeypatch.setattr(tray_icon, "_create_icon_image", lambda: object())
    tray_icon.run_tray_or_fallback(tracker, process_manager, storage, [None])
    assert not any(live_at_setup)
