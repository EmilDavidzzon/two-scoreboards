# Progress

**Finished on 26 December 2026.** The final commit of the results is `05b54112e780e538ab5a1dae29a799337b358fb0`. On 27 December 2026 the authorship text in the paper, dashboard, README and card was shortened at Emil's request. No result changed.

On 31 December 2026 a group of critics (Claude sessions) went through the project. What was changed is in [CRITIQUE.md](CRITIQUE.md). The commit and the counts below describe the state on 26 December 2026.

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
| Portfolio | card live, pull request 6 merged on 26 December 2026 with Emil's approval |

## Last round, asked for by Emil on 26 December 2026

All steps are done.

| Step | State |
|---|---|
| Ten corrections after the second audit | done in the files, see `SECOND_AUDIT.md` |
| Tests, build, push | done, 45 tests pass. Workflows are checked with the live site below |
| Card and screenshots in portfolio pull request 6 | done |
| Check by a fresh subagent that changes nothing, then fix real errors only | done. No wrong headline number. Four small errors confirmed and fixed: the number of capped odds changes (60 to 59), "three versions" in the discussion, an outdated answer in `AUDIT.md`, and missing "not registered" labels |
| Live dashboard and PDF equal the repository, at 375 and 1280 px | done. All 14 files are byte-identical, no sideways scrolling, both workflows green |
| Merge pull request 6, only if Emil's conditions hold | done, merge commit `4b22ec9` in the portfolio repository. The live card shows correctly at both widths and its three links open |
| Final commit named here | done, at the top |
