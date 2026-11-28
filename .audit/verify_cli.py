"""Exercise the installed CLI without touching the user's tracking data."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import date


def verify():
    with tempfile.TemporaryDirectory(prefix="trackly-smoke-") as folder:
        root = Path(folder)
        env = dict(
            os.environ, LOCALAPPDATA=folder, APPDATA=folder, HOME=folder,
            USERPROFILE=folder, XDG_DATA_HOME=folder, XDG_CONFIG_HOME=folder,
        )
        env.pop("PYTHONPATH", None)
        entrypoint = Path(sys.executable).with_name("trackly.exe" if os.name == "nt" else "trackly")
        assert entrypoint.is_file(), entrypoint

        def run(*arguments, success=True, input=None):
            result = subprocess.run(
                [str(entrypoint), *arguments],
                cwd=root, env=env, input=input, capture_output=True, text=True, timeout=20,
            )
            assert (result.returncode == 0) == success, (
                arguments, result.returncode, result.stdout, result.stderr,
            )
            assert "Traceback" not in result.stderr, result.stderr
            print("PASS", " ".join(arguments), f"exit={result.returncode}")
            return result.stdout

        location = subprocess.run(
            [sys.executable, "-c", "import trackly; print(trackly.__file__)"],
            cwd=root, env=env, capture_output=True, text=True, check=True,
        ).stdout.strip()
        print("Package:", location)
        run("help")
        run("--version")
        run("sysinfo")
        run("status")
        run("privacy", "app-only")
        run("idle", "threshold", "30s")
        run("categories", "set", "work", "Editor")
        run("categories", "add", "work", "Browser")
        run("goals", "set", "work", "1h")
        run("adjust", "Editor", "1m")
        for arguments in (
            ("today",), ("week",), ("month",), ("report", "--last", "7d"),
            ("report", "--from", date.today().isoformat()), ("history",),
            ("history", date.today().isoformat()), ("summary",), ("goals",),
            ("categories",), ("streak",),
        ):
            run(*arguments)
        run("export", "report.json")
        payload = json.loads((root / "report.json").read_text(encoding="utf-8"))
        assert payload["days"][0]["apps"]["Editor"]["time"] == 60
        run("export", "--csv", "report.csv")
        run("import-csv", "report.csv")
        run("export", "merged.json")
        merged = json.loads((root / "merged.json").read_text(encoding="utf-8"))
        assert merged["days"][0]["apps"]["Editor"]["time"] == 120
        run("clear", input="n\n")
        run("autostart", "on")
        run("autostart")
        run("autostart", "off")
        run("goals", "set", "work", "invalid", success=False)
        try:
            run("start")
            states = list(root.rglob("process_state.json"))
            assert len(states) == 1, states
            first = json.loads(states[0].read_text(encoding="utf-8"))
            run("start")
            assert json.loads(states[0].read_text(encoding="utf-8"))["pid"] == first["pid"]
            run("status")
            run("adjust", "Editor", "1m", success=False)
            run("clear", success=False)
            run("stop")
            stopped = json.loads(states[0].read_text(encoding="utf-8"))
            assert stopped["status"] == "stopped"
            assert not stopped.get("tracking_error")
            assert not (states[0].parent / "trackly.pid").exists()
        finally:
            subprocess.run(
                [str(entrypoint), "stop"],
                cwd=root, env=env, capture_output=True, timeout=20,
            )
        run("clear", input="y\ny\n")
        run("today")
        run("goals", "remove", "work")
        run("categories", "remove", "work")
        print("Installed CLI verification passed.")


if __name__ == "__main__":
    verify()
