# Preserve saved configuration

Status: resolved

Deleting the final category silently restores the built-in coding category.

Evidence: `tests/test_cli.py::test_removing_last_category_keeps_it_removed`.
Configuration transactions and interrupted-write cases are covered by regressions.

## Answer

Preserved empty categories and browser opt-outs. Validated settings and serialized
configuration updates under an OS lock with atomic replacement.
Configuration and privacy regressions passed. See [the issue map](../map.md).
