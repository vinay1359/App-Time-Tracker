# Repair contracts

Baseline: `edbcf3e`. Public commands and daily JSON aggregates remain supported.
No timeline, new tracking modes, cloud service, or schema migration.

## CLI errors and display

Keep command handlers and the existing routing. Dynamic names are literal Rich text.
Invalid input must produce a nonzero CLI status without a traceback.

Two shapes considered:

1. Thread success flags through every handler and the entry point.
2. Use one explicit CLI failure path for printing an error and exiting nonzero.

Choose the explicit failure path. These handlers run only as CLI operations.
Keep errors separate from reusable storage and tracking code, which must raise normal exceptions or return their documented result.

## History ownership

The daemon owns live daily totals. Manual correction, import, and deletion must not run concurrently with it.
Rechecking a PID alone is not sufficient protection against simultaneous start or stale data.
The process-lifecycle repair will provide an OS-backed exclusive ownership guard shared with these commands.

## Storage and lifecycle

Review two options before implementation: changing storage to a database, or retaining JSON with atomic writes and one writer.
Prefer retaining JSON. Preserve existing history and make failures visible rather than silently replacing corrupt history.
Record confirmed implementation details when the storage and lifecycle reviews return.

## Accepted lifecycle contract

Keep PID/state files for diagnostics, but use a standard-library OS file lock at
`tracker.lock` for exclusive ownership. A daemon holds that lock until final data flush.
`ProcessManager.history_write_access()` acquires the same lock for CLI history mutations
and refuses access while a daemon owns it. The lock file is persistent, not deleted.

Validate the exact daemon script and process creation time before stopping a process.
Request cooperative shutdown through a local identity-bound file, including on Windows.
`stop_running_process()` returns true only after confirmed exit; permission denial is failure.
The daemon checks requests independently of tray availability and flushes in `finally`.

Use a shared `backend/file_utils.py::atomic_write_json(path, payload)` for JSON replacement.
The helper writes a private temporary file beside the destination, flushes and syncs it,
then atomically replaces the destination. Failed writes leave the old file intact.

The parent owns storage, tracker, config, CLI, packaging and docs.
The lifecycle implementer owns process_manager, platform_utils, autostart, tray_icon,
trackly_daemon, a new file-lock helper, and their regression tests.

## Accepted accounting contract

Keep `today_data` as the public daily totals mapping. Internally own each loaded day in
one dictionary and retain only dirty days and the bounded idle-correction window.
Represent recent credited intervals as day/app/monotonic-start/monotonic-end slices.
Use monotonic elapsed time for durations; use wall time only to assign dates.
Split observed intervals at midnight. Exclude unobserved sampling gaps longer than
`max(10 seconds, three sample intervals)` instead of calling suspended time active.

One reentrant lock protects sampling, pause, resume, snapshots, and accounting.
Stop signals the worker, joins it, then saves under that lock, so no later checkpoint
can overwrite the final save. Save failures remain errors, and dirty totals remain in memory.

Idle correction removes credited slices after the configured input/grace cutoff,
including slices assigned to a previous app or previous day. This preserves the existing
grace option without requiring a persistent timeline or guessing human attention.

## Follow-up review decisions

Keep final flush outcomes in owner memory before diagnostic I/O. A clean stopped
acknowledgment must mean the final save succeeded, even when POSIX cannot report a
non-child exit code.

Sanitize terminal control characters at activity persistence and UI rendering boundaries.
Rich markup escaping alone does not remove ANSI/OSC control sequences.
Unknown direct privacy configurations fall back to app-only capture.

Require Python 3.11+ for patched Pillow 13.0.0. Also require patched setuptools 84.1.0
and wheel 0.48.0 build tools. Audit declared minimums as well as resolved dependencies.
