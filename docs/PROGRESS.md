# Progress

| Step | State |
|---|---|
| Gate, first run | failed G3 (87.9%), stopped, 26 December 2026 |
| Gate, second run after Emil's correction | all checks pass |
| Preregistration | committed and pushed before the first joint analysis |
| Main analysis, robustness, factor model, forecasts | done; factor model and forecasts run again after a fix to six currency series |
| Paper, dashboard, tests, workflows | done, live |
| Four independent checks | done, see `AUDIT.md` |
| Second audit prompt | `SECOND_AUDIT_PROMPT.md` |
| Second audit | done after publication, answered in `SECOND_AUDIT.md`; new calculations in `results/after_second_audit.json`, none registered |
| Portfolio | card in a pull request on the portfolio repository, for Emil to read and merge |

## Last round, asked for by Emil on 26 December 2026

For a restarted session: do the first open step.

| Step | State |
|---|---|
| Ten corrections after the second audit | done in the files, see `SECOND_AUDIT.md` |
| Tests, build, push | done, 45 tests pass. Workflows are checked with the live site below |
| Card and screenshots in portfolio pull request 6 | done |
| Check by a fresh subagent that changes nothing, then fix real errors only | done. No wrong headline number. Four small errors confirmed and fixed: the number of capped odds changes (60 to 59), "three versions" in the discussion, an outdated answer in `AUDIT.md`, and missing "not registered" labels |
| Live dashboard and PDF equal the repository, at 375 and 1280 px | open |
| Merge pull request 6, only if Emil's conditions hold | open |
| Final commit named here | open |
