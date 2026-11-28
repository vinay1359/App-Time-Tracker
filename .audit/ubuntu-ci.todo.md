# Ubuntu daemon test failure

Baseline: `fc0aa04`. Change only test process coordination, not daemon behavior.

- [x] Reproduce it yourself on the matching surface.
  - User's Ubuntu CI reports failure exit status lost after `psutil.wait()`.
  - Simulating the actual POSIX wait function bodies reproduced psutil exit 1
    followed by CPython Popen status 0 after the child was already reaped.
  - Native Linux verification is unavailable locally. Docker is not running.
- [x] Binary-search the cause.
  - Both waiters in the test collect the same child's exit status. Windows allows
    both waits, but POSIX `waitpid` consumes the status.
- [x] Plan the fix.
  - Request stop from a separate process. The test parent alone reaps the daemon.
  - Reap concurrently with the stop request so a Linux zombie cannot cause timeout.
- [ ] Verify on the same surface.
  - All four real-daemon cases and 51 lifecycle tests pass on Windows.
  - Full suite passes with 181 tests. Critical-error lint and diff checks pass.
  - Ponytail review confirms both exit-code assertions and cleanup are preserved.
  - Native Ubuntu CI remains unverified until the hosted workflow runs again.
- [ ] Stage the commits so the failing repro lands before the fix in git history.
  - skip: no commit or push requested.
- [ ] Run Opening a PR.
  - skip: no PR requested; GitHub CLI is unavailable on this host.
