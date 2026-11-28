# Repair portable verification and release checks

Status: resolved

The CI compile command passes literal `backend/*.py` and `cli/*.py` paths on Windows.

Evidence: running the CI command in PowerShell fails with `Invalid argument: 'backend/*.py'`.

Verify the package build, installed entry point, and publishing checks without publishing.

## Answer

Replaced wildcard compilation with `compileall` and added release verification.
Built the final source archive and wheel, installed the wheel outside the checkout,
and passed the installed CLI check. Hosted workflows were not run.
See [the issue map](../map.md).
