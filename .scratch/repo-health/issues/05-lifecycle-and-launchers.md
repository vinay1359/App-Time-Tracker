# Repair process ownership, shutdown, and launchers

Status: resolved

Baseline PID heuristics could terminate unrelated Python processes. Registration was
not exclusive, and cleanup could remove another owner's state. Windows termination
skipped the final flush. Tray failures could abort without cleanup.
Windows idle counters and command quoting also failed on valid inputs.

Evidence: independent baseline reproductions and `tests/test_process_manager.py`,
`tests/test_platform_utils.py`, `tests/test_launchers.py`, and `tests/test_daemon.py`.
The initial lifecycle regression run produced 25 failures.

Independent follow-up review also reproduced diagnostic-reporting failures disabling
stop polling, false successful shutdown after a crash, percent-containing tray paths,
and non-ASCII autostart paths.

## Answer

Added exclusive lifetime ownership and exact process identity checks. Shutdown is
cooperative and requires a completed, error-free acknowledgment. Final save errors
remain in memory before diagnostic writes, so POSIX non-child exit handling cannot
hide a failed flush. Old live daemons block history mutation and registration.
Native Windows path tests and independent lifecycle review passed.
See [the issue map](../map.md).
