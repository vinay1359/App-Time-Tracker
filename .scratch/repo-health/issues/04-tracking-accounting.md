# Repair time accounting and shutdown races

Status: resolved

The tracker copied yesterday's totals into today, counted sleep as activity, used
adjustable wall time for durations, and failed to retract idle time across app changes.
Concurrent checkpoints could overwrite the final shutdown save.
Session totals included prior runs. Failed saves and unknown windows were mishandled.

Evidence: the new accounting regressions first produced 8 failures and 2 passes.
Examples include 7200 active seconds during a sleep gap and 102 session seconds instead of 2.

Use monotonic durations, split observed intervals at midnight, keep a bounded idle
correction buffer, and serialize state with one lock. Preserve the daily JSON format.

## Answer

Repaired interval accounting, idle retraction, session totals, and synchronized saves.
Shutdown also stops sampling and flushes loaded days when rollover history is corrupt.
Accounting regressions and independent review passed. See [the issue map](../map.md).
