# Repair CLI validation and reporting

Status: resolved

Invalid CLI commands exit with status 0. Rich markup in window titles can crash reports.
App-specific goals count only the first matching title. Invalid date-range arguments are accepted.
History edits can race the daemon's in-memory totals and be overwritten.

Evidence: `tests/test_cli.py` on baseline `edbcf3e` produced 18 failures and 1 pass.
The failures include a 60-second result instead of 180 and `MarkupError` for `App[/oops]`.

Fix existing behaviour without adding commands. Refuse conflicting history writes while tracking.

## Answer

Corrected error statuses, literal output, goal aggregation, and argument validation.
History mutations now require exclusive access. CLI regressions and the installed
entry-point verification passed. See [the issue map](../map.md).
