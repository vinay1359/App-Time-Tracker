# Repository health

Baseline: `edbcf3e`. Existing features only. No commits or publishing.

Proof: reproduce defects with isolated tests, rerun each regression, exercise the CLI and daemon with temporary data, build/install a wheel, run lint and dependency checks, and obtain an independent review.

- [x] Frame: inventory the repo and capture the baseline.
- [x] Fan out: inspect tracking/storage and process/platform boundaries independently.
- [x] Aggregate: reproduce findings and record local issue files.
- [x] Reproduce it yourself on the matching surface.
- [x] Binary-search the cause.
  - Used focused failing regressions and source tracing. No historical bisect was needed.
- [x] Plan the fix.
- [x] Verify on the same surface.
- [ ] Stage the commits so the failing repro lands before the fix in git history.
  - skip: user requested repairs, not commits; keep regression tests with the fixes.
- [ ] Run Opening a PR.
  - skip: no PR or publication requested.
- [x] Run independent correctness and ponytail reviews.
  - Independent accounting and lifecycle verdicts passed after follow-up fixes.
- [x] Report verified repairs and remaining limits.
  - See `.scratch/repo-health/report.md`. Native Linux and full style cleanup are not claimed.
