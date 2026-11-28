# Render activity data as inert terminal text

Status: resolved

Rich markup in window titles could crash reports. A later inert StringIO check
also showed terminal control sequences surviving literal Rich Text rendering.
Imported activity names could preserve those control codes on disk.

Evidence: `tests/test_cli.py::test_window_titles_cannot_emit_terminal_control_sequences`
and `tests/test_storage.py::test_stored_activity_names_cannot_keep_terminal_control_codes`
both failed before stripping control codes at persistence and rendering boundaries.
The check used inert text in StringIO, not a real terminal command or external host.

Strip control codes from names and escape dynamic CLI text without changing
application-generated styles. Unknown privacy modes must also fail closed to app-only capture.

## Answer

Stripped control codes at storage and display boundaries and escaped dynamic Rich text.
Unknown privacy modes now capture app names only. Inert StringIO regressions and
independent boundary review passed. See [the issue map](../map.md).
