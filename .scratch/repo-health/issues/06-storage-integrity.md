# Repair history reads, writes, and exports

Status: resolved

Interrupted writes truncated valid history. Read failures became empty history and
allowed destructive overwrites. Today's reads bypassed validation.
CSV imports could claim successful writes that failed. Exports could overwrite
managed files and emit spreadsheet formulas as executable cells.

Evidence: storage/config regression runs first produced 49 failures.
`tests/test_storage.py` and `tests/test_file_utils.py` preserve old bytes on failures.
The added CSV interruption test reproduced an empty export replacing a valid one.

Keep one shared validated read path and atomic file replacement. Refuse conflicting
live-history mutations instead of trying to merge a stale daemon snapshot.

## Answer

Added validated reads and atomic JSON/CSV replacement. Failed writes preserve old
files. Protected managed files from export replacement and escaped CSV formula cells.
Range reads inspect existing dates and tolerate files removed after the scan.
Storage regressions and independent review passed. Multi-day imports remain
per-day commits, as documented. See [the issue map](../map.md).
