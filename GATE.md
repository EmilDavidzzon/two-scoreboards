# PASS

26 December 2026, 19:12 UTC (this line first said 19:15, which was after the file's own commit at 19:14; corrected after an independent check). All seven checks pass after one correction to G3, made by Emil Fekete Davidsson. The first run of the gate failed G3 and ended with STOP at 18:55 UTC. Its report is kept below, unchanged.

## What was changed, and when

G3 counted 12-hour steps by day. That put Friday 12:00 to Saturday 00:00 UTC in the count, although Brent closes on Friday evening, and it contradicted section 5 of the build prompt, which merges closed periods into the next open step. Emil corrected the wording after the first run:

- Points run from Monday 00:00 to Friday 12:00 UTC. Friday 12:00 to Monday 00:00 is one step. Holidays and holes in the data count as missing. The 90% threshold is unchanged.
- The G2 step counts use the same calendar.
- The cut-off for H2 is taken from simulations with no injected gap, because the first run gave 8.1% false alarms at the 5% level.
- Wang (2026) was added to G5.

No odds had been compared with the real order of oil returns when the first run failed, when the correction was made, or when this report was written.

## Checks

| Check | Threshold | Measured | Result | Evidence |
|---|---|---|---|---|
| G1 GitHub | public repository, Pages, push to portfolio | scopes `repo`, `workflow`; admin on the portfolio repository | pass | `gh auth status`, `gh api` |
| G1 LaTeX | natbib, booktabs and a figure compile | yes, with a user-level TinyTeX | pass | test document |
| G1 Python | 3.12 | 3.12.16 | pass | `requirements.txt` |
| G2 contracts | 12 PortWatch, 40 political | 15 and 68 | pass | `config/contracts.yaml` |
| G2 steps | 280 with a usable price in both arms | 316 (312 if both ends must be usable) | pass | `src/gate/calendar.py`, `results/gate/calendar_steps.csv` |
| G2 steps before and after 1 August | 120 and 120 | 156 and 160 (153 and 159) | pass | same |
| G2 alignment | 95% within 0.01 | 40 of 40 comparable points; 8 more had no 1-minute price in the first 10 minutes | pass | `results/gate/alignment.csv` |
| **G3 Brent** | **90% of G2 steps with a price at both ends** | **95.6% (302 of 316); 95.5% (298 of 312) if both odds must be usable** | **pass** | `src/gate/calendar.py` |
| G3 WTI | fetched, no threshold | 96.8% (306 of 316) | n/a | same |
| G4 estimates | 2 before August, 4 after, 3 publishers | 4, 9 and 4 | pass | `config/dark_estimates.yaml` |
| G4 visibility | average ratio after 1 August below half of before | 0.065 against 0.258, a quarter | pass | `results/gate/visibility.csv` |
| G5 novelty | no earlier test of the settlement source | none found, Wang (2026) included | pass | `docs/SEARCH_LOG.md` |
| G6 H1 power | 80% | 93.6% | pass | `results/gate/power.json`, 4,000 samples, 1,999 draws each |
| G6 H1 false alarms | at most 8% | 5.4% | pass | same |
| G6 H2 power | 80%, else exploratory | 96.2% with the calibrated cut-off p ≤ 0.038 | pass | same; cut-off from samples 1 to 2,000, power from 2,001 to 4,000 |
| G6 H2 false alarms | none set | 5.6% with the calibrated cut-off, on samples not used to set it | n/a | same |
| G7 core papers | all open and readable | all 10 | pass | list below |

The new counts equal the separate count made by Emil (302 of 316, and 298 of 312). A step without any odds price at its end has no odds change and is not counted. Counting those as well would give 308 of 323.

## A fault in the Brent series that the gate does not cover

Yahoo's `BZ=F` sometimes jumps to another contract month within the day and back again. On 22 July it fell about 11% in one hour and rose about as much three hours later while WTI hardly moved. The rule in `src/model/steps.py` flags an hour when Brent moves by more than 2% and by more than 2% relative to WTI in the same direction. It uses oil prices only and was fixed before any odds were joined.

G3 asks for a price at both ends, and these steps have one, so they count as covered. **If steps that start and end on different contract months were counted as missing, G3 would read 275 of 316, 87.0%, and fail.** The definition of G3 was not changed to include or exclude this. Section 5 sets steps with a roll to missing, and the same is done with these steps in the main test. That leaves 264 steps with both arms and a clean return, 126 before 1 August and 138 after. G6 was run on exactly those steps.

The simulation in the first run already merged closed periods into the next open step. It was run again because the contract jumps remove more steps. The shuffle was also changed so that each block of returns is used once, instead of drawn with replacement.

## G7: versions downloaded

NBER refused scripted downloads, so other open versions were used.

| Paper | Version |
|---|---|
| Snowberg, Wolfers, Zitzewitz (2007) | FRBSF WP 2006-08 and IZA DP 1996 |
| Snowberg, Wolfers, Zitzewitz (2011) | IZA DP 5640 |
| Giannone, Lenza, Primiceri (2015) | ECB WP 1494 |
| Bańbura, Giannone, Reichlin (2010) | ECB WP 966 |
| Banco de España Occasional Paper 2616 (2026) | publisher's PDF; Appendix B.1 read: the Hormuz traffic contract enters the same loading formula as the peace-deal contracts |
| Känzig (2021) | MPRA 106249 |
| Diercks, Katz, Wright (2026) | FEDS 2026-010 |
| arXiv 2607.09951 | version 5; closure table on page 114 |
| Bernanke, Boivin, Eliasz (2005) | FEDS 2004-03 |
| Wolfers, Zitzewitz (2006) | IZA DP 2092 |

---

# First run of the gate: STOP

26 December 2026, 18:55 UTC

G3 failed. It asks for a Brent price at both ends of at least 90% of the 12-hour steps in G2. Brent (`BZ=F`) has one for 275 of 313 steps, 87.9%.

Of the 38 missing steps, 32 are Friday 12:00 to Saturday 00:00 UTC. Brent closes at 21:00 or 22:00 UTC on Fridays, so the 23:00 bar the gate asks for does not exist. The other six fall around US holidays or in two holes in Yahoo's data. Yahoo's chart endpoint and `yfinance` return the same bars.

This cannot change with time or with another data source. Filling all six other gaps would give 281 of 313, 89.8%. Every day-based way of counting steps that I tried also fails (74% to 88%).

The result depends on how the gate counts a closed market. Without the Friday evening steps the share is 97.9%. The prompt does not say to leave them out, and I only saw that it mattered after seeing the number, so I did not make that choice.

The other six checks passed. No odds were compared with the real order of oil returns. No GitHub repository was created and nothing was published.

## Checks

| Check | Threshold | Measured | Result | Evidence |
|---|---|---|---|---|
| G1 GitHub | public repository, Pages, push to portfolio | scopes `repo`, `workflow`; admin on the portfolio repository | pass | `gh auth status`, `gh api`; nothing was created |
| G1 LaTeX | natbib, booktabs and a figure compile | yes, with latexmk in the user-level TinyTeX; `adjustbox` was added without a password | pass | test document in the scratch folder |
| G1 Python | 3.12 | 3.12.16 | pass | `requirements.txt` |
| G2 contracts | 12 PortWatch, 40 political | 15 and 68 | pass | `config/contracts.yaml`; all rules texts read |
| G2 steps | 280 with a usable price in both arms | 313 (310 if both ends must be usable) | pass | `src/gate/coverage.py` |
| G2 steps before and after 1 August | 120 and 120 | 155 and 158 (152 and 158) | pass | `src/gate/coverage.py` |
| G2 alignment | 95% within 0.01 | 40 of 40 comparable points, all exact; 8 more points had no 1-minute price in the first 10 minutes of the bucket | pass | `results/gate/alignment.csv` |
| **G3 Brent** | **90% of G2 steps with a price at both ends** | **87.9% (275 of 313); 87.7% if both odds must be usable** | **fail** | `results/gate/brent_coverage.csv` |
| G3 WTI | fetched, no threshold | 88.8% | n/a | same file |
| G4 estimates | 2 before August, 4 after, 3 publishers | 4, 9 and 4 (IEA, EIA, Kpler, Windward) | pass | `config/dark_estimates.yaml`, each number read in its source |
| G4 visibility | average ratio after 1 August below half of before | 0.065 against 0.258, a quarter | pass | `results/gate/visibility.csv` |
| G5 novelty | no earlier test of the settlement source | none found | pass | `docs/SEARCH_LOG.md`, with what could not be read |
| G6 H1 power | 80% | 95.7% (98.0% if only the starting price must be usable) | pass | `results/gate/power.json`, 1,000 samples, 1,999 draws |
| G6 H1 false alarms | at most 8% | 5.3% (5.4%) | pass | same file |
| G6 H2 power | 80%, else exploratory | 98.4% (96.6%); false alarms 8.1% (7.2%) | pass | same file |
| G7 core papers | all open and readable | all 10 | pass | list below |

## G7: versions downloaded

NBER refused scripted downloads, so other open versions were used.

| Paper | Version |
|---|---|
| Snowberg, Wolfers, Zitzewitz (2007) | FRBSF WP 2006-08 and IZA DP 1996 |
| Snowberg, Wolfers, Zitzewitz (2011) | IZA DP 5640 |
| Giannone, Lenza, Primiceri (2015) | ECB WP 1494 |
| Bańbura, Giannone, Reichlin (2010) | ECB WP 966 |
| Banco de España Occasional Paper 2616 (2026) | publisher's PDF; Appendix B.1 read: the Hormuz traffic contract enters the same loading formula as the peace-deal contracts |
| Känzig (2021) | MPRA 106249 |
| Diercks, Katz, Wright (2026) | FEDS 2026-010 |
| arXiv 2607.09951 | version 5; closure table on page 114 |
| Bernanke, Boivin, Eliasz (2005) | FEDS 2004-03 |
| Wolfers, Zitzewitz (2006) | IZA DP 2092 |

## Not checked

- How late the first price in a 12-hour bucket can be for contracts that had closed before 26 November. The 12-hour value is the first price in the bucket, and in 8 of the 48 recent points that was not at its start.
- The price archive has gaps of up to 13 days in April for the contracts trading then. The step counts above already reflect them; why the points are missing was not looked into.
- Vortexa's figures in the pinned table are only quoted by a secondary source, so they were not used.
