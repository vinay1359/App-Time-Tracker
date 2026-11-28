# Repository health report

Status: resolved

Baseline: `edbcf3e`. Scope: existing application features, tests, packaging, workflows, and documentation.
Assumed load: one local desktop user, with a background daemon and concurrent CLI commands.
No new tracking features, database migration, commits, releases, or publishing.

## Repairs

### Time accounting

Use monotonic elapsed time instead of adjustable wall time. Split observed intervals
at midnight without copying yesterday's totals. Exclude long unobserved gaps.
Retract idle time across app switches and midnight. Serialize checkpoints, pause,
resume, and shutdown so old snapshots cannot overwrite the final save.
Session totals no longer include earlier runs. Unknown foreground windows do not
extend the last application indefinitely.

Evidence: `tests/test_tracker.py`. Initial accounting regressions produced
8 failures and 2 passes. One sleep-gap test observed 7200 active seconds instead of zero.

### Storage and settings

Replace files atomically after successful serialization and syncing. Preserve old
files after failed writes. Share validated history reads, reject unreadable/corrupt
files instead of replacing them, and report failed imports/saves.
Protect full configuration updates with an OS-backed lock. Preserve empty categories,
privacy opt-outs, and consistent name normalization.

Evidence: `tests/test_storage.py`, `tests/test_config.py`, and `tests/test_file_utils.py`.

### Process ownership and shutdown

Use a lifetime OS lock instead of PID-file races. Validate exact script and process
creation time before requesting a stop. Never terminate unrelated Python processes.
Refuse conflicting history writes and unlocked older daemons.
Stop cooperatively on Windows and flush before releasing ownership.
Diagnostic failures must not disable stop polling or hide a failed final save.

Evidence: `tests/test_process_manager.py` and `tests/test_daemon.py`, including real
temporary child processes and simulated POSIX non-child exit behavior.

### Privacy and terminal output

Enforce browser-title opt-outs and fail closed for unknown privacy modes.
Render untrusted titles/names literally. Strip terminal control codes at persistence
and rendering boundaries. Escape spreadsheet formula cells while preserving export/import round trips.
Prevent exports from replacing managed history, settings, or ownership files.

Evidence: privacy, inert StringIO, and CSV regression tests. No external exploit
target, clipboard operation, or spreadsheet execution was used.

### Existing commands

Return nonzero status for failures. Reject invalid arguments, ranges, and nonfinite
durations. Sum all matching titles for application goals. Preserve removal of the
last category. Current streaks must reach today or yesterday.
Read stop totals after the final flush and label daily totals accurately.

Evidence: `tests/test_cli.py` and `.audit/verify_cli.py`.

### Platform integration

Fix unsigned Windows idle-counter wraparound. Use native CMD quoting that preserves
spaces, percent signs, exclamation marks, and non-ASCII paths.
Generate valid Desktop Entry quoting. Fall back when optional tray initialization fails.

Evidence: native Windows command tests and cross-platform parser/mocked API tests.
Native Linux desktop behavior was not executed.

### Packaging and dependency security

Replace PowerShell-incompatible wildcard compilation with `compileall`.
Run tests, lint, and dependency checks before publishing.
Audit declared minimums as well as fresh resolved installs.

Require patched Pillow 13.0.0, setuptools 84.1.0, and wheel 0.48.0 or newer.
Remove the unused python-dateutil runtime dependency.
Pillow 13 requires Python 3.11+, so Python 3.10 support is explicitly removed from
metadata, documentation, and CI rather than silently disabling the tray.

## Verification

- Full regression suite passed with **181 tests** on Windows and Python 3.13.
- Critical-error lint passed with `python -m ruff check . --select E9,F63,F7,F82`.
- Compilation and `git diff --check` passed.
- Source archive and wheel built successfully with isolated patched build tools.
- The final wheel was installed into a separate temporary environment. Its actual
  `trackly` entry point passed `.audit/verify_cli.py` outside the source directory.
  Checks covered reports, settings, import/export totals, history edits, isolated
  autostart files, duplicate-start refusal, live-history mutation refusal, and
  cooperative stop with a clean persisted acknowledgment.
- `pip check` reported no broken requirements.
- Advisory scans found no known vulnerabilities in the installed wheel's dependencies
  or the declared runtime and build minimums. The unpublished Trackly distribution
  itself has no advisory-database entry and was reviewed as source.
- Independent accounting/persistence and lifecycle/CLI reviews passed after fixes.
  The final acknowledgment recheck passed 7 focused regressions and 51 lifecycle tests.
- The final ponytail review found no additional demonstrated correctness or security
  defect at the assumed single-user load.

Full default Ruff lint is not clean. It reports 240 findings, including import order,
older type annotations, unused imports, and exception-handling rules. The repair
does not claim a full lint cleanup.

The original five tests passed before repair. Added regressions were run failing
before their corresponding fixes. The reusable CLI verification script uses a
temporary profile and temporary autostart paths. Its normal start command samples
the live desktop with app-only capture into that temporary profile.

## Remaining limits

- Native Linux GUI, actual login startup, physical suspend/resume, power loss, and
  hosted CI were not exercised on this Windows/Python 3.13 host.
- CSV imports commit one day at a time. A later failure can leave earlier days imported.
- Records are local but not encrypted. Account access and backups remain sensitive.
- Power loss or forced termination can lose activity since the last successful checkpoint.
- Unresponsive shutdown reports failure instead of force-killing and claiming saved data.
- Stop an older running version before upgrading.

## Attention

Reviewed by independent GPT-6.1 Sol sessions. Model-family diversity was not established.
Passing tests and clean advisory scans do not prove the absence of every vulnerability.
The work did not alter real tracking history or real autostart entries.

Prove It Works required the final installed-wheel check, not just source tests.
See [the issue map](map.md) for resolved tickets.
