# Preserve the daemon exit status in the Ubuntu regression test

Status: claimed

Ubuntu CI failed `test_real_daemon_cooperative_stop_flushes_final_interval`
for a deliberately failed final save. The stop result correctly reported failure,
and stderr contained the expected save exception, but Popen reported exit zero.

The test called `ProcessManager.stop_running_process()` from the daemon's parent.
Its psutil wait reaped the child on POSIX. CPython's subsequent Popen wait received
`ChildProcessError` and substituted exit status zero. Windows permits both waits.

Evidence: the reported Ubuntu/Python 3.11 failure and a local simulation using the
actual psutil and CPython POSIX wait bodies produced psutil exit 1, then Popen status 0.

Request the stop from a sibling process while the parent reaps the daemon.
Keep assertions for both the stop result and daemon exit code. Do not weaken save
failure checks or alter production shutdown behavior.

## Answer

Updated `tests/test_daemon.py` to launch the stop requester separately and reap
the daemon before collecting the requester. Both exit statuses remain asserted,
along with saved history, diagnostics, and ownership cleanup.

All 51 lifecycle tests and the full 181-test suite pass on Windows. Critical-error
lint and diff checks pass. No production code changed.
The ticket remains claimed pending native Ubuntu CI confirmation.
See [the issue map](../map.md).
