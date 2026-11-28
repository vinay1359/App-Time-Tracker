# Trackly Deployment Guide

This guide explains how to release Trackly publicly so people can install it with:

```bash
pip install trackly-cli
```

It is written as a simple checklist. Follow it from top to bottom.

Use Python 3.11 or higher. Stop older Trackly daemons before upgrading.
The distribution name is `trackly-cli`; the installed command is `trackly`.
PyPI installation below applies only after you publish and verify the package.

---

## What Is Already Done

These release-ready files are already in this repo:

- `pyproject.toml` - modern Python package metadata
- `.github/workflows/ci.yml` - test and lint workflow
- `.github/workflows/publish.yml` - PyPI publish workflow
- `tests/` - regressions for accounting, storage, configuration, privacy, CLI, and lifecycle behavior
- `README.md` - includes user commands and setup instructions

The old `setup.py` is now only a compatibility shim. The real package config is in
`pyproject.toml`.

---

## Step 1 - Clean Your Local Project

From the project folder:

```bash
python -m pip install -e ".[dev]"
git status
python -m compileall -q trackly.py trackly_daemon.py backend cli
python -m pytest
python -m ruff check . --select E9,F63,F7,F82
```

The compile command works in both PowerShell and Unix shells.
This lint command checks critical errors, not the full default Ruff rule set.

Expected result:

- No Python syntax errors
- Tests pass
- `git status` only shows changes you intentionally made

---

## Step 2 - Pick The PyPI Package Name

The code currently uses this package name:

```toml
name = "trackly-cli"
```

Before release, check if the name is available:

1. Go to https://pypi.org/project/trackly-cli/
2. Confirm the name is available or that you control the existing project.
3. If the name is taken, choose another name, for example:
   - `trackly-desktop`
   - `trackly-time`
   - `trackly-local`

If you change the package name, update the `name` field in `pyproject.toml`:

```toml
name = "trackly-cli"
```

Also update distribution names and artifact filenames in installation and release
instructions. The wheel uses underscores where the distribution name uses hyphens.

Keep the command name as `trackly`:

```toml
[project.scripts]
trackly = "trackly:main"
```

That means people can still run:

```bash
trackly start
```

---

## Step 3 - Make The GitHub Repo Public

1. Open the GitHub repository.
2. Go to `Settings`.
3. Scroll to `Danger Zone`.
4. Choose `Change visibility`.
5. Select `Public`.

Do this only after you are comfortable with the code, README, license, and history being public.

Before making it public, check that there are no secrets:

```bash
git grep -n "password\|secret\|token\|api_key\|credential"
```

The project should not contain API keys, passwords, private tokens, or personal files.

---

## Step 4 - Push The Release-Ready Code

Commit and push everything:

```bash
git add .
git commit -m "Prepare Trackly for public release"
git push origin main
```

Then open GitHub and confirm the CI workflow runs.

The CI workflow should run:

- tests on Windows and Ubuntu
- tests on Python 3.11, 3.12, and 3.13
- a strict Ruff syntax/undefined-name check
- package builds
- installed-dependency and declared-minimum advisory checks on Windows and Ubuntu

Do not publish to PyPI until CI passes.

---

## Step 5 - Create A PyPI Account

1. Go to https://pypi.org/account/register/
2. Create an account.
3. Enable two-factor authentication.
4. Keep your account recovery codes somewhere safe.

You do not need to create a long-lived PyPI API token if you use trusted publishing.

Official docs:

- https://docs.pypi.org/trusted-publishers/

---

## Step 6 - Configure PyPI Trusted Publishing

Trusted publishing allows GitHub Actions to publish to PyPI without storing a password or token.

In PyPI:

1. Go to your PyPI account.
2. Open `Publishing`.
3. Add a new trusted publisher.
4. Choose GitHub.
5. Fill the fields:

```text
Owner: vinay1359
Repository name: App-Time-Tracker
Workflow name: publish.yml
Environment name: pypi
```

If you renamed the GitHub repo, use the new repo name.

The workflow file already exists here:

```text
.github/workflows/publish.yml
```

Important: the environment name in PyPI must match this line in the workflow:

```yaml
environment: pypi
```

---

## Step 7 - Build Locally Once

Install build tools:

```bash
python -m pip install --upgrade build
python -m build
```

This creates:

```text
dist/
```

You should see files like:

```text
trackly_cli-1.2.0.tar.gz
trackly_cli-1.2.0-py3-none-any.whl
```

If this fails, fix the build before publishing.

Official packaging guide:

- https://packaging.python.org/en/latest/tutorials/packaging-projects/

---

## Step 8 - Test Install Locally

Create a fresh temporary virtual environment outside the project:

```bash
cd ..
python -m venv trackly-release-test
```

Windows:

```powershell
.\trackly-release-test\Scripts\Activate.ps1
```

Linux:

```bash
source trackly-release-test/bin/activate
```

Install the wheel:

```bash
pip install App-Time-Tracker/dist/trackly_cli-1.2.0-py3-none-any.whl
trackly help
trackly sysinfo
```

If the package name changed, the wheel filename will also change.

Use the new environment's Python to run `App-Time-Tracker/.audit/verify_cli.py`
from this parent directory for a broader installed-command check. It redirects
history, settings, and startup entries into a temporary profile. It starts a real
daemon with app-only desktop sampling, then stops it and removes the temporary files.

```bash
python App-Time-Tracker/.audit/verify_cli.py
```

---

## Step 9 - Create A GitHub Release

Use semantic versions:

```text
v1.2.0
v1.3.0
v2.0.0
```

For the first public release:

1. Go to GitHub.
2. Open `Releases`.
3. Click `Draft a new release`.
4. Tag: `v1.2.0`
5. Title: `Trackly v1.2.0`
6. Release notes:

```text
Trackly v1.2.0

- Local-first app time tracking for Windows and Linux
- App-only tracking by default
- Idle detection
- Daily goals
- Categories
- Week, month, and custom range reports
- CSV import/export
- Login autostart
```

7. Publish the release.

Publishing the GitHub release triggers `.github/workflows/publish.yml`.

If trusted publishing is configured correctly, the package will publish to PyPI automatically.

---

## Step 10 - Verify PyPI

After the publish workflow finishes:

1. Open the PyPI project page.
2. Confirm the version is visible.
3. Install it in a fresh environment:

```bash
python -m venv fresh-trackly-test
source fresh-trackly-test/bin/activate
pip install trackly-cli
trackly help
```

Windows activation:

```powershell
.\fresh-trackly-test\Scripts\Activate.ps1
```

If you had to use a different package name:

```bash
pip install trackly-cli
trackly help
```

---

## Step 11 - Update README Install Section

After PyPI is live, update the README so the first install option is:

```bash
pip install trackly-cli
```

Recommended README install section:

````markdown
## Install

```bash
pip install trackly-cli
trackly help
trackly start
```

For development from source:

```bash
git clone https://github.com/vinay1359/App-Time-Tracker.git
cd App-Time-Tracker
pip install -e .
```
````

Do not advertise `pip install trackly-cli` until you have published and verified that package.

---

## Step 12 - Optional: Add pipx Install

For CLI tools, `pipx` is often cleaner because it installs the command in an isolated environment:

```bash
pipx install trackly-cli
```

You can add this to the README after PyPI works.

Official pipx docs:

- https://pipx.pypa.io/

---

## Step 13 - Marketing Checklist

Do not post everywhere on day one. First make sure installation works for a friend or a second machine.

Good first places:

1. GitHub README
2. Reddit `r/commandline`
3. Reddit `r/Python`
4. Reddit `r/linux`
5. Hacker News `Show HN`
6. AlternativeTo.net as an alternative to ActivityWatch, ManicTime, and RescueTime

Simple launch message:

```text
I built Trackly, a local-first terminal app for tracking desktop app usage on
Windows and Linux. It stores data locally, tracks app names by default, supports
idle detection, goals, categories, CSV export, and weekly/monthly reports.

Install:
pip install trackly-cli

GitHub:
https://github.com/vinay1359/App-Time-Tracker
```

Positioning:

- Do not say "best time tracker".
- Say "local-first terminal app time tracker".
- Emphasize privacy, no account, no cloud, CSV export, and simple commands.

---

## Step 14 - Maintenance Routine

For every release:

1. Update version in `pyproject.toml`.
2. Update `cli/banner.py` version.
3. Update README current version if needed.
4. Run:

```bash
python -m pytest
python -m ruff check . --select E9,F63,F7,F82
python -m compileall -q trackly.py trackly_daemon.py backend cli
python -m build
trackly help
trackly sysinfo
```

5. Commit:

```bash
git add .
git commit -m "Release v1.3.0"
git push origin main
```

6. Create GitHub release tag `v1.3.0`.
7. Confirm PyPI publish completed.

---

## Useful Agent Prompt

Use this prompt when you want an agent to prepare the next release:

```text
You are working on Trackly, a local-first Python CLI app for app time tracking.
Prepare a release without changing unrelated behavior.

Tasks:
1. Check git status and inspect pyproject.toml, README.md, cli/banner.py, and workflows.
2. Update the version to VERSION_HERE in pyproject.toml and cli/banner.py.
3. Run pytest, the CI critical-error lint command, compileall, and python -m build.
4. Review the diff for accidental secrets, generated files, or unrelated changes.
5. Update affected docs for command, requirement, privacy, storage, or compatibility changes.
6. Summarize exactly what changed and what passed.

Do not publish, tag, or push unless I explicitly ask.
```

---

## Official References

- Python packaging tutorial: https://packaging.python.org/en/latest/tutorials/packaging-projects/
- PyPI trusted publishing: https://docs.pypi.org/trusted-publishers/
- GitHub Actions for Python: https://docs.github.com/actions/guides/building-and-testing-python
- PyPI publish action: https://github.com/pypa/gh-action-pypi-publish
- pipx: https://pipx.pypa.io/
