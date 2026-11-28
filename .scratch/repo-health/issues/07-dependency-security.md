# Require patched dependency versions

Status: resolved

The declared Pillow 12.2.0 minimum and setuptools 77.0.3 build minimum have known
advisories, although fresh installations chose newer versions and passed the scan.
Audit both resolved installations and declared lower bounds.

Evidence: `pip-audit` against `.audit/runtime-minimums.txt` and
`.audit/build-minimums.txt` before their floor updates.
Known fixes require Pillow 13.0.0 and setuptools 84.1.0.

Pillow 13 requires Python 3.11+. Keep the complete feature set with patched
dependencies by requiring Python 3.11+, rather than silently disabling the tray
on Python 3.10. Update package metadata, requirements, CI, and documentation.

## Answer

Updated runtime and build minimums and explicitly required Python 3.11+.
Installed-dependency and minimum-version advisory scans found no known vulnerabilities.
CI and release workflows now check both. See [the issue map](../map.md).
