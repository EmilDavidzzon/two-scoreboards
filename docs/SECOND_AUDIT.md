# Second audit

After publication, the whole project was audited once more on 26 December 2026, in a separate session with the prompt in [SECOND_AUDIT_PROMPT.md](SECOND_AUDIT_PROMPT.md). It read commit d4dce4d. Its report stands below, unchanged apart from the level of the headings. First comes what was done about each finding.

No registered estimate, contract list or tanker estimate was changed. The numbers in the list below come from this project's own code, [src/analysis/after_second_audit.py](../src/analysis/after_second_audit.py), and are in [results/after_second_audit.json](../results/after_second_audit.json). **None of these calculations was registered, and all were done after the results.** They can differ from the audit's in the third decimal.

## What was done

| # | Finding | What was done |
|---|---|---|
| 1 | "9 times out of 10" without its condition | The abstract, introduction, conclusion, README, dashboard and portfolio card now say that it applies to the registered test with its cap, and that a gap of 0.040 is not excluded without the cap. The registered sentence itself is kept word for word. The robustness section says that most of the uncapped gap comes from the step 12 June 12:00 to 15 June 00:00 UTC: 0.025 with it and 0.006 (−0.020 to 0.031) without it. The step was picked after seeing the results. The audit's power figure without the cap (79%) was not calculated again |
| 2 | Kpler's crossings and volumes | The paper and the dashboard say that October and November rest on crossings (18 to 28% of the pre-war level) and that Kpler's volumes for the same weeks were 48 to 74%. With volumes PortWatch saw about 5% of the tankers after 1 August instead of 7%. The registered figures are kept. The main test with the visibility ratio was not run again with volumes |
| 3 | No whole family left out | New table in the paper's appendix, with the version without controls. Without the final-nuclear-deal contracts the gap is 0.022 (−0.018 to 0.062), which includes 0.040. Without the blockade contracts the change after August is 0.003 (−0.049 to 0.054). Both are in the text |
| 4 | The failed check in the README and on the dashboard | Both now give the first result, 87.9%, and say that the wording was changed after that number was seen but before any odds were compared with oil returns |
| 5 | "If anything the PortWatch odds explain more" | Removed from the dashboard |
| 6 | June and July | Corrected in the paper and on the dashboard. Against Table B.6 in Veetil and Vemmarath PortWatch saw about 27% of the tankers in June, 27% in July and 15% in 1 to 15 August. The audit calls the table's figures the IEA's. The table's note says that this holds for March and April, and that later months are Gulf exports less bypass. They are described that way |
| 7 | `make` in a clean clone | Confirmed and fixed. `report/Makefile` now always asks latexmk, which builds the paper in a clean clone |
| 8 | "The yardstick works" | Now said of the period as a whole. The paper adds that the response after 1 August rests on the blockade contracts: −0.036 with them and −0.022 (−0.053 to 0.008) without |
| 9 | Dates with larger placebo estimates | Confirmed. The sentence now includes the days up to early August and from 13 October |
| 10 | Five wordings | All confirmed and corrected: the power simulation with shuffled returns is named, the clause on clerical errors is in 13 of 15 contracts, "would settle that" is now "would be a more direct test", the checks found two errors in the code, and the cited study rests on 529,408 contracts |
| | The cap as the choice that mattered most | It came from the project's instructions and was registered, so it had not been logged as a choice. It is now in [DECISIONS.md](DECISIONS.md) and in the paper's list of decisions |

---

## Audit of two-scoreboards (commit d4dce4d, 26 December 2026)

**Yes, the main result can be trusted as worded, provided "9 times out of 10" is read as applying to the registered test, which caps the largest 1% of odds changes at each end.**

Nothing I found changes the main numbers, and nothing must be fixed. My own code, written from PREREGISTRATION.md alone, gives a gap of 0.003 (−0.019 to 0.025) against the published 0.003 (−0.020 to 0.026). For the change after 1 August it gives 0.028 (−0.017 to 0.073) against 0.028 (−0.019 to 0.075).

### Findings, worst first

Names like abstract:2 mean file and line in `report/sections/`. Findings 1 to 7 should be fixed, 8 to 10 are optional.

| # | Where | What is wrong | How I know | Main numbers |
|-|-----|-----------|-----------|---|
| 1 | abstract:2, introduction:8, conclusion:4, `docs/portfolio_card.html:5` | "9 times out of 10" is given without its condition. README, dashboard and robustness:36 say later that a 0.040 gap is not excluded without the cap, but not that one step causes this | My simulation finds a 0.040 gap in 93% of samples with the cap, 79% without. The uncapped gap is 0.025; without 12 June 12:00 to 15 June 00:00 it is 0.005 (−0.019 to 0.030) | No change |
| 2 | ais:10, `config/dark_estimates.yaml:11-15`, `site/index.html:57` | Traffic at 18–28% of pre-war in October and November rests on Kpler's tanker crossings. The same briefings put oil volumes at 48–74%. Kpler's 83% for September is a volume, so much of the fall is a change of measure | Saved briefings. ais:21 says measures are mixed, but not this. With volumes PortWatch saw 5% after 1 August, not 7%, and the visibility variant's change goes from 0.023 to 0.020 (raw p 0.07 to 0.04, or 0.10 after calibration and Holm) | No change |
| 3 | robustness:13 | Contracts are left out one at a time, never a whole family | Without the final-nuclear-deal contracts the gap is 0.022 (−0.018 to 0.062), so 0.040 is not excluded. Without the blockade contracts it is −0.007 (−0.030 to 0.016) and the change after August 0.003 | Move, but no gap is significant |
| 4 | `README.md:11`, `site/index.html:148` | README does not say the failed check was reworded. The dashboard does, but not that the failing number had been seen. GATE.md, PREREGISTRATION.md and the appendix tell it in full | Compared the texts. I also count 87.0% | No change |
| 5 | `site/index.html:93` | "If anything the PortWatch odds explain more", but favar:45 says not to read this as a finding | Compared the texts | No change |
| 6 | ais:23, `site/index.html:146` | No estimate is said to cover June or July, but IEA Table B.6, already used for two others, has both | Saved table. PortWatch saw 27% in both months and 15% in 1–15 August, which supports the August date | No change |
| 7 | `README.md:34` | `make` does nothing in a clean clone, because the committed PDF counts as up to date | Ran it. With the PDF deleted, the paper builds with identical text | No change |
| 8 | results:4 | "The yardstick works" holds for the whole period. After August it rests on the blockade contracts | Late response −0.036; without them −0.022 (−0.052 to 0.007) | No change |
| 9 | robustness:21 | Dates listed as giving larger estimates omit early August and mid to late October | 8 of 24 and 8 of 21 published draws there do | No change |
| 10 | design:6; contracts:6; conclusion:6; `site/index.html:149`; `report/citation_audit.md:12` | `src/gate/power.py` joined odds with (shuffled) oil in the registration commit. The clerical-error clause is in 13 of 15 contracts, not all. "Would settle that" is too strong. The log lists two code errors, not one. 800,000 contracts should be 529,408 | Code, contract rules, log, cited paper | No change |

**The choice that mattered most** is the cap, which `docs/DECISIONS.md` mentions only as an added check. Without it the gap is 0.025 (−0.011 to 0.060) and the change after August −0.014. Among the choices listed there, asking for a usable price only at the start of a step moves the numbers most (0.007 and 0.002). The paper also lacks a version without controls (0.009 and 0.011).

### What I tried to break and could not

- **Order of events.** GitHub's log shows the registration pushed at 19:14:06 UTC, the main code at 19:15:32 and the result at 19:15:54. The registration never changed and its hash matches `results/main.json`. Later corrections are logged with numbers before and after.
- **Numbers.** The yardstick, both groups' responses before and after 1 August, and the ridge and elastic net forecast cells match within 0.0003. Brent variance shares match within 0.1 points. The placebo share is 47.0% over all 185 possible dates, against 47.5%.
- **Data.** 474 of 475 raw files match their hashes; the last is a disclosed failed download. Ten random contracts match Polymarket's live rules and prices. The tanker estimates match the saved sources.
- **Timing.** No undisclosed leak through daylight saving, weekends, expiries, foreign closes or training windows.
- **Sources.** All 28 works have a row in SOURCES.md and all 27 PDFs match their hashes. The 18 works I checked support their sentences. The only third-party PDF in the repository is CC BY 4.0.
- **Reproduction.** 43 tests pass. The site works by keyboard and at 320 px, though long contract names are cut off.

**Compared with docs/AUDIT.md**, opened after my findings were saved (I had already read the paper's audit appendix): it had the sensitivity to the cap, the weak August test and the doubt about 1 August. New here are 2 to 8, the June step in 1 and most of 10. The fixes it describes were made wherever I checked, except the date list (9), the clerical-error clause and the 800,000 figure (10).

### What I could not check

- Anything before the first commit: the first feasibility run, when the wording changed, and whether anyone looked at real results. That rests on the project's own account.
- Yahoo's prices against another source, earlier versions of PortWatch's counts, and whether the tanker sources still match the saved copies.
- The matched version, the calibrated p-value, and the random forest and boosting forecasts, which I did not recalculate.
- Wang (2026) beyond its abstract, and seven links that refused automated access. Every cited work has another link that worked.
